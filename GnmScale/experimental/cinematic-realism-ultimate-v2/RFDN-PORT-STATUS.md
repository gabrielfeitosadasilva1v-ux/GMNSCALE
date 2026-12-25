# RFDN x4 — auditoria de portabilidade para GnmScale

## Estado real (25/12/2026)

O checkpoint oficial `RFDN_AIM.pth` foi recuperado do repositório MIT `njulj/RFDN` e validado localmente com o código original:

- `load_state_dict(..., strict=True)`: passou, sem chaves ausentes ou inesperadas.
- Parâmetros: 433.448.
- Tensores no state_dict: 128.
- Entrada de teste: 1×3×16×16.
- Saída observada: 1×3×64×64 (super-resolução ×4).
- Checkpoint original: 1.754.927 bytes.

## Arquitetura verificada

- Entrada RGB → convolução inicial de 3×3 para 50 canais.
- Quatro blocos RFDB em sequência.
- Cada RFDB usa conexões de destilação residual, LeakyReLU e atenção ESA.
- Fusão dos quatro níveis, convolução residual e PixelShuffle ×4.
- A implementação oficial usa operações espaciais adicionais (pooling, interpolação e atenção ESA), além das convoluções.

## Por que ainda não é instalável em models/

O arquivo `.pth` contém pesos serializados do PyTorch. Não é o `weights.bin` nativo do GnmScale e não inclui shaders PS4 `.sb`.

A rede completa não corresponde ao passe único `conv_fused_residual` do Femto. A portabilidade exige decompor a arquitetura em passes Compute, implementar e validar os operadores ESA/pooling/interpolação, definir buffers e layout de pesos, compilar shaders para PS4 base GFX7 e integrar o manifesto ao loader. O PRX atual é compilado; não temos o fonte do loader nem confirmação de que ele aceite uma nova topologia arbitrária.

## Próxima implementação necessária

1. Exportar o state_dict para um formato intermediário determinístico (FP32 little-endian e índice de tensores).
2. Implementar referência numérica CPU/GPU e testes de equivalência por camada.
3. Converter convoluções e PixelShuffle em shaders Compute GFX7.
4. Implementar ESA, pooling e resize com tratamento de borda idêntico ao PyTorch.
5. Medir memória temporária e custo por quadro no PS4 Slim.
6. Só então gerar manifest/shaders/pesos no formato exato reconhecido pelo GnmScale e testar com backup.

## Restrições de segurança

- Não modificar o `gnmscale_plugin.prx` original.
- Não alterar FBFG, Frame Generation, FPS, limites ou rotinas relacionadas.
- Não sobrescrever modelos/perfis existentes.
- Não instalar o checkpoint `.pth` diretamente em `GnmScale/models/`.
- Intensidade de referência permanece 1.00.
- Não declarar compatibilidade ou execução no PS4 antes de um teste real.

Fonte: https://github.com/njulj/RFDN (licença MIT; manter o arquivo LICENSE junto da implementação).
