# Comparativo experimental de upscaling

Esta pasta é isolada para comparar os modelos usando a mesma captura original do jogo.

## Regras de segurança
- Não alterar `gnmscale_plugin.prx`, FBFG, Frame Generation, FPS, multiplicador FG ou parâmetros relacionados.
- Não alterar os modelos originais em `GnmScale/models/`.
- Não substituir texturas nem arquivos do RDR2.
- Não declarar um modelo compatível até validar formato de pesos, kernels compilados, manifesto e carregamento pelo plugin.
- A comparação visual deve usar a mesma imagem, mesma resolução de entrada e mesma intensidade; registrar também artefatos e custo de processamento quando houver medição real.

## Modelos a comparar
1. FBSR3 Pico/Fidelity/Femto — referência visual atual do usuário; escala declarada 1x.
2. FBSR-v3 — arquitetura com capacidade declarada até 4x no manifesto, mas isso não comprova saída 4K no runtime.
3. FSR1-RCAS — nitidez/contraste local, não é super-resolução neural.
4. FSRCNN — candidato externo de super-resolução neural; requer conversão e compilação para o formato GNM/PS4.
5. ESPCN — candidato externo leve; requer conversão e compilação para o formato GNM/PS4.

## Ficha de avaliação por captura
- Modelo e versão:
- Resolução de entrada/saída efetivamente observada:
- Detalhe fino (grama, cabelo, pelo, tecido, madeira):
- Contornos e serrilhado:
- Halo/oversharpening:
- Ruído/flicker:
- Cores e HDR:
- Tempo/custo GPU medido:
- Carregamento confirmado no seletor:
- Execução confirmada no PS4:
- Resultado:

## Estado
Aguardando a captura original do RDR2 para gerar comparações lado a lado. Sem a imagem de origem, qualquer prévia seria inventada e não serviria como avaliação.
