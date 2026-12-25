#!/usr/bin/env python3
"""Train SRNetFemto-compatible 3x3(3->4)+1x1(4->3) residual weights.

This creates weights.bin only. It deliberately does not claim shader/runtime compatibility.
Input dataset: GnmScale/dataset/CUSA03041/*_rgb.raw (960x540 RGB8).
"""
from __future__ import annotations
import argparse, glob, json, os, random, struct
from pathlib import Path
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

W, H = 960, 540

class Femto(nn.Module):
    def __init__(self):
        super().__init__()
        self.head = nn.Conv2d(3, 4, 3, padding=1, bias=True)
        self.tail = nn.Conv2d(4, 3, 1, bias=True)
    def forward(self, x):
        return x + self.tail(F.leaky_relu(self.head(x), negative_slope=0.1))

def load_frames(root: Path):
    paths = sorted(glob.glob(str(root / "*_rgb.raw")))
    frames = []
    for p in paths:
        a = np.fromfile(p, dtype=np.uint8)
        if a.size != W * H * 4:
            raise ValueError(f"{p}: expected {W*H*4} RGBA8 bytes, got {a.size}")
        # Capture metadata declares rgba8; alpha is not part of the RGB model input.
        rgba = a.copy().reshape(H, W, 4)
        rgb = rgba[:, :, :3].copy()
        t = torch.from_numpy(rgb).permute(2,0,1).float()/255.0
        frames.append(t)
    if len(frames) < 2:
        raise ValueError("Need at least two RGB raw frames from the captured game dataset.")
    return frames

def degrade(x):
    # Synthetic reconstruction degradation: mild blur + subpixel resampling + low-amplitude quantization.
    y = F.avg_pool2d(F.pad(x, (1,1,1,1), mode="reflect"), 3, stride=1)
    h, w = y.shape[-2:]
    nh, nw = max(8, int(h*0.88)), max(8, int(w*0.88))
    y = F.interpolate(y, size=(nh,nw), mode="bilinear", align_corners=False)
    y = F.interpolate(y, size=(h,w), mode="bilinear", align_corners=False)
    if random.random() < 0.5:
        y = y + torch.randn_like(y) * 0.002
    return y.clamp(0,1)

def pack_weights(model: Femto, path: Path):
    vals = []
    # Manifest layout: [out][tap][input-slice][component], four padded input components.
    hw = model.head.weight.detach().cpu().numpy()  # [4,3,3,3]
    for oc in range(4):
        for ky in range(3):
            for kx in range(3):
                for ic in range(4):
                    vals.append(float(hw[oc,ic,ky,kx]) if ic < 3 else 0.0)
    hb = model.head.bias.detach().cpu().numpy()
    vals.extend(float(v) for v in hb)  # offset 144, four values
    tw = model.tail.weight.detach().cpu().numpy() # [3,4,1,1]
    for oc in range(4):  # Cout is padded to four channels in the packed tail.
        for ic in range(4):
            vals.append(float(tw[oc,ic,0,0]) if oc < 3 else 0.0)
    tb = model.tail.bias.detach().cpu().numpy()
    vals.extend(float(v) for v in tb)
    vals.append(0.0) # padded fourth tail bias
    if len(vals) != 168:
        raise AssertionError(f"Expected 168 float32 values, got {len(vals)}")
    raw = struct.pack("<168f", *vals)
    path.write_bytes(raw)
    if len(raw) != 672:
        raise AssertionError("weights.bin must be exactly 672 bytes")
    return {"float_count":len(vals), "bytes":len(raw), "sha256":__import__("hashlib").sha256(raw).hexdigest()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default="GnmScale/dataset/CUSA03041")
    ap.add_argument("--out", default="femto-trained")
    ap.add_argument("--epochs", type=int, default=150)
    ap.add_argument("--steps-per-epoch", type=int, default=80)
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--patch", type=int, default=64)
    ap.add_argument("--seed", type=int, default=20261225)
    args = ap.parse_args()
    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed)
    torch.set_num_threads(max(1, min(4, os.cpu_count() or 1)))
    frames = load_frames(Path(args.dataset))
    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    model = Femto()
    opt = torch.optim.Adam(model.parameters(), lr=0.001)
    best = float("inf")
    history = []
    for epoch in range(args.epochs):
        model.train(); losses=[]
        for _ in range(args.steps_per_epoch):
            batch=[]
            for _b in range(args.batch):
                frame=random.choice(frames)
                y=random.randint(0, H-args.patch); x=random.randint(0, W-args.patch)
                batch.append(frame[:,y:y+args.patch,x:x+args.patch])
            target=torch.stack(batch)
            inp=torch.cat([degrade(t.unsqueeze(0)) for t in target], dim=0)
            pred=model(inp)
            # Pixel + edge losses discourage oversmoothing and excessive halos.
            pix=F.l1_loss(pred,target)
            gx=lambda z: z[:,:,:,1:]-z[:,:,:,:-1]
            gy=lambda z: z[:,:,1:,:]-z[:,:,:-1,:]
            edge=F.l1_loss(gx(pred),gx(target))+F.l1_loss(gy(pred),gy(target))
            loss=pix+0.20*edge
            opt.zero_grad(set_to_none=True); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            opt.step(); losses.append(float(loss.detach()))
        mean=float(np.mean(losses)); history.append(mean)
        if mean < best:
            best=mean
            pack_weights(model, out/"weights.bin")
        if (epoch+1)%10==0:
            print(f"epoch={epoch+1}/{args.epochs} loss={mean:.6f} best={best:.6f}", flush=True)
    final_meta=pack_weights(model,out/"weights-final.bin")
    best_raw=(out/"weights.bin").read_bytes()
    best_meta={"float_count":len(best_raw)//4,"bytes":len(best_raw),"sha256":__import__("hashlib").sha256(best_raw).hexdigest()}
    (out/"training.json").write_text(json.dumps({
        "architecture":"Conv3x3(3->4)+LeakyReLU(0.1)+Conv1x1(4->3)+residual",
        "dataset_frames":len(frames),"epochs":args.epochs,"steps_per_epoch":args.steps_per_epoch,
        "best_training_loss":best,"last_training_loss":history[-1],
        "best_weights":best_meta,"final_weights":final_meta,"warning":"Synthetic degradation on a small captured game dataset; visual quality and PS4 runtime are not yet validated."
    },indent=2)+"\n")
    print(json.dumps(meta), flush=True)

if __name__=="__main__":
    main()
