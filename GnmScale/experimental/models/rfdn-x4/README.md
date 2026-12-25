# RFDN x4 — candidato de novo upscaler global

Status: **pesquisado; ainda não integrado ao carregador do GnmScale**.

## Origem
- Projeto: https://github.com/njulj/RFDN
- Arquitetura: Residual Feature Distillation Network (RFDN)
- Licença do repositório: MIT (manter LICENSE e atribuição ao redistribuir)
- Checkpoint oficial: `trained_model/RFDN_AIM.pth` (1,754,927 bytes no GitHub no momento da inspeção)
- Implementação: `RFDN.py` e `block.py`

## O que o modelo faz
- Super-resolução neural real, com saída 4x via PixelShuffle.
- Entrada RGB; rede convolucional com 4 blocos RFDB, fusão de características e convolução residual.
- Foi publicado como rede leve para super-resolução eficiente; não é apenas sharpen.
- Pode processar quadros capturados no pipeline, então a intenção é ser independente do jogo. A aplicação global depende de o GnmScale conseguir inserir o processamento na cadeia de imagem de cada jogo.

## Por que é o primeiro candidato
É uma rede de SR dedicada, com pesos treinados e código público, e oferece escala 4x verdadeira no modelo de referência. É um candidato mais alinhado ao objetivo de reconstruir resolução/detalhe do que FSR1-RCAS, que é somente nitidez.

## Bloqueios técnicos antes de ativar
1. O checkpoint é PyTorch `.pth`; GnmScale usa shaders PS4 compilados `.sb` e pesos binários próprios. Não basta copiar o checkpoint para a pasta de modelos.
2. A rede precisa ser convertida para uma sequência de kernels compute compatíveis com o PS4 base/Slim (GCN GFX7), com pesos no layout esperado pelo novo runtime.
3. O plugin `gnmscale_plugin.prx` está compilado e seu código-fonte/carregador não está presente no repositório. Ainda não está demonstrado que ele aceite um novo `engine`, manifesto ou pipeline 4x.
4. Aumentar a saída 4x pode exceder os limites de memória/banda/tempo de GPU no PS4 Slim. É necessário medir antes de disponibilizar como opção global.
5. A compilação de um shader `.sb` isolado não integra o pipeline do plugin automaticamente.

## Formato de trabalho planejado
- Converter checkpoint para pesos float32 little-endian e validar a contagem/layout de cada camada.
- Implementar/compilar kernels compute para GFX7; testar leitura de texturas, padding, convoluções, ativações e PixelShuffle.
- Fazer um protótipo isolado sem alterar os modelos existentes.
- Só depois adaptar o carregador/manifesto, se a interface do plugin permitir.
- Verificar o seletor e executar testes em jogos diferentes.

## Proteções
Não tocar em `fbfg-*`, `fgsim`, parâmetros FG/FPS, `gnmscale_plugin.prx` original, perfis ativos nem arquivos de jogo. Esta pasta não é carregada pelo GnmScale.
