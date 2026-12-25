# CINEMATIC REALISM ULTIMATE v2 — perfil combinado

## O que esta entrega realmente e

Este pacote cria uma configuracao experimental nova para o RDR2 que combina:
- FBSR-v3 como reconstrutor/upscaler base;
- controles FBSR de detalhe, nitidez adaptativa, denoise, deartifact e anti-aliasing;
- controles sutis de AO, GI, reflexos, bloom, sombras e realces;
- cor/contraste cinematograficos sem saturacao exagerada;
- pos-processamento ja declarado pelo proprio config do GnmScale (tone, AO e AA).

**Importante:** isto e um perfil combinado de recursos ja implementados no GnmScale. Nao e uma nova rede neural treinada, nao contem pesos novos e nao deve ser colocado em `GnmScale/models/`. Nao vou rotular uma configuracao como um modelo novo.

## Por que ainda nao existe um novo modelo binario

O repositório contem o runtime compilado em `gnmscale_plugin.prx`, mas nao os fontes HLSL e o exportador de pesos do FBSR-v3. O manifest do FBSR-v3 descreve 16 kernels e um layout especifico de 25.335 floats. Trocar o nome do modelo ou editar pesos sem o exportador correto pode causar recusa do manifest, corrupcao de imagem ou crash.

Para produzir um modelo neural realmente novo, ainda precisamos do codigo-fonte/treinamento/exportador compativel do criador, ou reconstruir e validar toda a cadeia de kernels e pesos. Esta entrega nao finge que essa etapa foi concluida.

## Aplicacao segura

1. Fazer backup de `GnmScale/profiles/user/CUSA03041/u1.ini`.
2. Nao substituir o perfil inteiro: aplicar somente as chaves listadas no arquivo INI.
3. Preservar todas as chaves `fg_*`, `fps_cap`, `fg_mult`, `fg_model`, `fg_target`, `fg_async`, `game_res`, `out_mode` e quaisquer outras nao listadas.
4. Manter `intensity=1.00` como referencia inicial.
5. Testar primeiro em area segura, com comparacao A/B e mesma cena.
6. Se houver imagem lavada, halos, cintilacao, crash ou queda anormal, restaurar o backup.

## O que avaliar

- grama, cabelo, pelo, tecido, madeira e detalhes distantes;
- serrilhado em cercas, fios e silhuetas;
- shimmering/flicker durante movimento e panoramicas;
- halos claros/escuros em volta de contornos;
- sombras e realces sem esmagar pretos ou estourar ceu;
- pele e vegetacao sem saturacao artificial;
- HDR ligado, se ja funciona na configuracao atual, sem alterar FG;
- temperatura e estabilidade do PS4 observadas pelo usuario (nao presumidas).

## Limites

- Saida 2160p nao significa renderizacao 4K nativa.
- Os controles de GI/AO/reflexos sao efeitos aproximados do pipeline, nao ray tracing.
- Nenhum teste de carregamento ou execucao no PS4 foi realizado nesta entrega.
- Frame Generation, FPS e o plugin PRX permanecem intocados.
