# Femto rebuild workbench — NÃO INSTALÁVEL

Status: **fonte experimental; ainda não é um modelo GnmScale**.

Esta branch foi criada separada de `main`. Nenhum arquivo original foi substituído. O objetivo é reconstruir de forma auditável o caminho de um modelo de uma passagem, usando como referência o manifesto público `fbsr3-pico-fidelity-femto/fp16/manifest.json`.

## O que foi implementado aqui

- `net_fused_candidate.hlsl`: reconstrução experimental do passe conv 3x3 → LeakyReLU → tail 1x1 → residual.
- `verify_femto_assets.py`: verificador independente de manifesto, contagem/layout de pesos FP32 little-endian e cabeçalho do shader GNM.
- Este documento separa fatos confirmados de hipóteses ainda não verificadas.

## Fatos confirmados no manifesto de referência

- Um passe `conv_fused_residual`.
- Entrada e saída RGB; largura oculta 4.
- Grupo 8×8×1.
- 168 floats FP32 (672 bytes).
- Head: pesos em offsets 0–143 e bias em 144–147.
- Tail: pesos em 148–163 e bias em 164–167.
- O intervalo de intensidade declarado é 148–167.
- Raio espacial 1.

## Hipóteses que NÃO podem ser tratadas como ABI confirmada

O manifesto não documenta os registradores HLSL, os descritores GNM, o layout do constant buffer, o tratamento exato de bordas nem a semântica matemática da saída residual. O shader candidato usa bindings convencionais apenas para tornar a reconstrução concreta. Eles precisam ser comparados com o shader original por engenharia reversa antes de qualquer compilação utilizável.

## Testes

Execute:

```bash
python3 verify_femto_assets.py \
  --manifest ../../models/fbsr3-pico-fidelity-femto/fp16/manifest.json \
  --weights ../../models/fbsr3-pico-fidelity-femto/fp16/weights.bin \
  --shader ../../models/fbsr3-pico-fidelity-femto/fp16/net_fused.sb
```

O script só confirma consistência estática dos arquivos e cabeçalho. Não valida ISA, bindings, CRC, despacho ou execução no PS4.

## Próximo bloqueio real

Para gerar um `.sb` novo e carregável ainda precisamos:
1. Confirmar a ABI real do shader com o autor ou com reversão do shader binário.
2. Obter/replicar o compilador e as opções exatas usadas no shader original (o manifest diz DirectX 11 / `cs_5_0`).
3. Treinar pesos com um conjunto de imagens pareadas de degradação realista, não inventar pesos nem renomear o checkpoint RFDN.
4. Validar saída numérica contra uma implementação de referência.
5. Só então verificar compatibilidade do pass no PRX e executar em PS4 Slim.

**Não copie esta pasta para `models/`.** Ela não contém um modelo instalável. Frame Generation, FPS, PRX e perfis não foram alterados.


## Weight-training pipeline

`train_femto.py` trains the exact 3→4→3 residual topology described by the existing Femto manifest and packs 168 little-endian FP32 values into the manifest's declared offsets. The workflow reuses the known-good Femto `.sb` and manifest in a separate model directory; the output is a candidate for PS4 testing, not a claim of measured visual improvement.

Packing correction: the tail stores 16 padded weights (4 output × 4 input) followed by 4 padded biases, matching offsets 148 and 164 in the Femto manifest.
