// EXPERIMENTAL RECONSTRUCTION ONLY — NOT A DROP-IN GnmScale SHADER.
// The bindings below are hypotheses; the private PRX/shader ABI is not published.
// Reference manifest: SRNetFemto, conv_fused_residual, 8x8x1, 168 FP32 weights.

Texture2D<float4> input_lr : register(t0);
StructuredBuffer<float> W : register(t1);
RWTexture2D<float4> result : register(u0);

cbuffer FemtoParams : register(b0)
{
    uint width;
    uint height;
    float intensity;
    float padding0;
};

float load_input(uint2 p, uint channel)
{
    p = min(p, uint2(width - 1, height - 1));
    float4 v = input_lr.Load(int3(p, 0));
    return channel == 0 ? v.r :
           channel == 1 ? v.g :
           channel == 2 ? v.b : 0.0;
}

[numthreads(8, 8, 1)]
void main(uint3 tid : SV_DispatchThreadID)
{
    const uint2 p = tid.xy;
    if (p.x >= width || p.y >= height) return;

    // Head: 4 output features, 3x3 taps, input channels padded to 4.
    float h[4];
    [unroll] for (uint oc = 0; oc < 4; ++oc) {
        float acc = W[144 + oc];
        [unroll] for (uint ky = 0; ky < 3; ++ky) {
            [unroll] for (uint kx = 0; kx < 3; ++kx) {
                int2 q = int2(p) + int2(kx, ky) - int2(1, 1);
                q = clamp(q, int2(0, 0), int2(width - 1, height - 1));
                [unroll] for (uint ic = 0; ic < 4; ++ic) {
                    float x = ic < 3 ? load_input(uint2(q), ic) : 0.0;
                    uint wi = ((oc * 9 + ky * 3 + kx) * 4 + ic);
                    acc += x * W[wi];
                }
            }
        }
        h[oc] = acc >= 0.0 ? acc : 0.1 * acc;
    }

    // Tail: 1x1, four hidden features to RGB.
    float3 residual;
    residual.r = dot(float4(h[0], h[1], h[2], h[3]), float4(W[148], W[149], W[150], W[151])) + W[164];
    residual.g = dot(float4(h[0], h[1], h[2], h[3]), float4(W[152], W[153], W[154], W[155])) + W[165];
    residual.b = dot(float4(h[0], h[1], h[2], h[3]), float4(W[156], W[157], W[158], W[159])) + W[166];

    float4 original = input_lr.Load(int3(p, 0));
    float3 enhanced = saturate(original.rgb + intensity * residual);
    result[p] = float4(enhanced, original.a);
}
