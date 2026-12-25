# Engenharia reversa GnmScale — auditoria ampliada
Data: 25/12/2026
Alvo: PS4 Slim / GFX7 / RDR2 CUSA03041
Branch de trabalho: experiment/cinematic-realism-ultimate-v2

## Resultado executivo

A inspeção estática do repositório, dos manifests, do perfil CUSA03041, do config gerado, do log, do benchmark e das discussões públicas confirma que o GnmScale tem uma cadeia real de compute shaders GNM e dois caminhos de super-resolução FBSR (v3 multi-kernel e Femto fused), além de RCAS. Não há, porém, código-fonte do plugin nem fontes HLSL/GLSL/SPIR-V dos kernels FBSR neste repositório. O plugin está presente apenas como PRX compilado.

Não foi possível produzir honestamente um modelo novo carregável no GnmScale nesta etapa: o formato de manifest sozinho não define a ABI completa de recursos, descritores, sincronização, alocação de tensores e passes do plugin. Um shader GNM isolado não é um modelo instalável.

## 1. Conteúdo efetivamente inspecionado

- `GnmScale/gnmscale_plugin.prx`: 1.498.736 bytes; PRX compilado.
- `GnmScale/models/fbsr-v3/fp16/`: manifest, 16 shaders compute .sb e weights.bin de 101.340 bytes.
- `GnmScale/models/fbsr3-pico-fidelity-femto/fp16/`: manifest, net_fused.sb e weights.bin de 672 bytes.
- `GnmScale/models/fsr1-rcas/fp16/`: manifest e rcas.sb; RCAS é sharpening, não uma rede neural.
- `GnmScale/models/post/`: shaders post.sb, postcomp.sb, postcopy.sb, postdz.sb e mvsynth.sb.
- `GnmScale/models/reshade-rt/`: shaders de cópia, profundidade e mip.
- `GnmScale/config-CUSA03041.ini` e `profiles/user/CUSA03041/u1.ini`.
- `GnmScale/app.log` e `GnmScale/benchmark.txt`.
- Workflows que extraem o ZIP e empacotam RFDN como material de pesquisa.
- A árvore completa do repositório: não contém fontes .hlsl, .glsl, .comp ou .spv dos kernels FBSR; o caminho de treinamento indicado no manifest é um caminho local Windows do autor.

## 2. O que o config realmente diz sobre FBSR

O próprio config descreve FBSR-v2/v3 assim:
- `fbsr_scale=1..4`: a rede faz upscale interno por esse fator e depois o resultado é reduzido de volta ao tamanho do frame (supersampling).
- `fbsr_proc=1..4`: a rede executa sobre 1/N de cada lado; 1 é resolução completa e mais pesado.
- Se escala e proc forem múltiplos compatíveis, o trabalho pode ser combinado em um único shader.
- `fbsr_band=16..256`: linhas por faixa no caso geral; faixas maiores reduzem número de passadas, mas usam mais memória.
- Os 19 controles visuais são parâmetros do FBSR, não substituem os pesos da rede.

Consequência: `fbsr_scale=2` NÃO significa que o PS4 passa a renderizar ou apresentar 4K. O config descreve supersampling interno com retorno à resolução original do frame. `game_res=3` pede 1920x1080 apenas aos jogos que consultam a resolução do sistema. Resolução de saída da TV e resolução interna do jogo são coisas diferentes.

## 3. Perfil atual CUSA03041 confirmado no repositório

O perfil tem:
- `model=fbsr3-pico-fidelity-femto`
- `sr=1`, `intensity=1.00`
- `fbsr_scale=2`, `fbsr_proc=2`, `fbsr_band=64`
- todos os 19 controles FBSR em 0.00;
- efeitos post (tone, AO, AA, sharp etc.) em sua maioria desligados;
- `reshade=1`, `reshade_addons=1`.

O perfil também contém diversas opções FG e FPS. Elas não fazem parte desta experiência e não devem ser modificadas. O arquivo ativo no repositório não coincide em todos os valores com as notas antigas da conversa; antes de aplicar qualquer mudança no console, exportar e conferir o perfil real atual do PS4.

## 4. Limitações descobertas no plugin

Strings do PRX confirmam referências a:
- `manifest.json`, `weights.bin` e arquivos `.sb`;
- tipo de pass `conv_fused_residual`;
- offsets e contagens de floats para pesos e intensidade;
- erros de manifest, shader, tipo de pass, tamanho e layout de pesos;
- caminhos distintos para FBSR multi-pass e Femto fused.

O log do plugin mostra leitura e análise dos shaders GNM (registradores, VGPR/SGPR, thread group e LDS). Isso prova que os shaders são efetivamente interpretados pelo runtime, mas não revela a ABI completa para adicionar um novo engine.

O PRX é binário; não há fonte para alterar o loader de forma segura. Não tentar patch binário às cegas.

## 5. Auditoria dos shaders já existentes

Os 18 shaders dos três pacotes FBSR-v3/Femto/RCAS examinados têm o container GNM reconhecível:
- magic `Shdr` no offset 36;
- versão 7.2;
- estágio compute (4);
- target GFX7/PS4 base (modo 1).

A validação de cabeçalho não valida ISA, CRC, bindings, recursos, sincronização nem execução. Os 16 nomes de kernel do FBSR-v3 têm arquivos .sb correspondentes no manifest.

## 6. Caminho aberto para compilação de shaders

Projeto público encontrado: https://github.com/PS4-OpenGNM/opengnm-psbc

A documentação descreve SPIR-V → NIR → ACO → GCN ISA → container Shader Binary GNM, com target legado PS4 base GFX7. O compilador anuncia suporte a compute; o README reporta validação em hardware PS4 real para VS+PS, não prova integração de compute shader com GnmScale.

Referências:
- https://github.com/PS4-OpenGNM/opengnm-psbc
- https://ps4-opengnm.github.io/opengnm/guides/shaders/
- https://ps4-opengnm.github.io/opengnm-stack/getting-started/

Isto resolve a etapa genérica de geração de container .sb, mas NÃO resolve o formato de pass, bindings e alocação que o PRX privado espera.

## 7. Candidato de rede independente: RFDN

Código público: https://github.com/njulj/RFDN
Artigo: https://arxiv.org/abs/2009.11551
Licença no repositório: MIT (preservar atribuição e licença).

A implementação consultada usa:
- entrada RGB;
- 50 canais de características;
- convolução inicial 3x3;
- quatro RFDB em sequência;
- cada RFDB contém convoluções de destilação e refinamento, ativações LeakyReLU e ESA;
- concatenação/fusão 1x1;
- convolução residual 3x3;
- reconstrução x4 por convolução + PixelShuffle.

A implementação contém ESA com max-pooling, convoluções e interpolação bilinear. Portanto, não é um único shader trivial. Uma conversão fiel precisa de múltiplos kernels e buffers intermediários, ou de fusões cuidadosamente verificadas. O checkpoint PyTorch .pth não pode ser renomeado para weights.bin.

Risco específico PS4 Slim:
- 50 canais em resoluções intermediárias geram muitos acessos e buffers;
- x4 aumenta área de saída por 16 em relação à entrada;
- custo, memória e largura de banda podem ser proibitivos se processar frame full-res;
- primeiro protótipo deve medir resoluções pequenas e tiled, sem integração no plugin.

## 8. O que os fóruns e perfis públicos revelam

Reddit r/ps4homebrew, anúncio do criador (9 Oct 2026):
https://www.reddit.com/r/ps4homebrew/comments/1x1w146/gnm_scale_homebrew_ps4_for_frame_gen_and/
O autor diz que desenvolveu um modelo de melhoria de imagem e continuou o projeto como GNM SCALE, com FBSR e FBFG próprios. O anúncio não publica o código-fonte do modelo.

Discussão de usuários:
https://www.reddit.com/r/ps4homebrew/comments/1y2p16a/gnmscale_all_games_at_60_fps_shaders_and_much_more/
Usuários relatam incompatibilidade em alguns jogos, crashes em certas cenas e diferenças entre builds de teste e vídeo de apresentação. São relatos individuais, não benchmarks controlados.

Repositório de perfis do desenvolvedor:
https://github.com/FrankBarretta/GnmScale-Game-Profiles
A documentação declara explicitamente que esse repositório contém apenas perfis; o GnmScale é distribuído separadamente. Perfis marcam se foram testados em console. Isto não é a fonte do plugin nem do treinamento.

Outras discussões:
- https://www.reddit.com/r/PS4Mods/comments/1y2p0sl/gnmscale_all_games_at_60_fps_shaders_and_much_more/
- https://www.reddit.com/r/ps4homebrew/comments/1xp0kum/gnm_scale_is_incredible_for_pro_owners/

## 9. Plano técnico para chegar a um modelo realmente novo

Fase A — recuperar contrato do runtime:
1. obter do autor documentação/fonte do loader ou um SDK de modelo;
2. confirmar schema completo do manifest, bindings, formatos de textura, dispatch, sincronização, precisão e alocação;
3. construir harness de teste independente que despache um compute shader GFX7 mínimo e valide leitura/escrita de imagem.

Fase B — prova de conceito RFDN:
1. fixar versão do checkpoint e arquitetura exata;
2. exportar pesos por camada e validar shapes, ordem, bias e precisão;
3. converter convoluções para kernels GFX7;
4. implementar ESA/pooling/interpolação/pixelshuffle;
5. verificar saída contra PyTorch com imagens fixas e métricas;
6. medir GPU time, pico de memória e artefatos em 720p/escala reduzida.

Fase C — integração GnmScale:
1. somente com contrato de loader confirmado, implementar manifest e passes aceitos;
2. manter o PRX original intacto até haver código-fonte/SDK e plano de rollback;
3. adicionar modelo em pasta separada;
4. testar seleção, carregamento, execução e retorno à tela inicial;
5. validar em PS4 Slim real antes de chamar instalável.

Fase D — aparência cinematográfica:
- preservar detalhe fino e evitar sharpening agressivo;
- redução adaptativa de ruído e aliasing;
- estabilização temporal apenas se houver acesso seguro ao histórico/motion vectors;
- gradação de cor sutil como pós-processamento separado;
- não chamar AO/GI/reflexos screen-space de ray tracing ou iluminação fisicamente correta.

## 10. Proteções inegociáveis

- Não tocar em FBFG, Frame Generation, FPS, modelos `fbfg-*`, `fgsim`, nem parâmetros `fg_*`/ `fps_cap`.
- Não modificar `gnmscale_plugin.prx` sem fonte, autorização e plano de recuperação.
- Não substituir modelos originais.
- Intensidade de referência permanece 1.00.
- Não afirmar que a tela do PS4 Slim virou 4K nativo.
- Não declarar compilado, carregável ou testado em console sem evidência de execução real.

## Conclusão

A engenharia reversa estática avançou: foi mapeado o conteúdo dos modelos, o contrato parcial do loader, os parâmetros reais do FBSR, o perfil RDR2, a diferença entre supersampling interno e resolução de saída, a rota de compilação GNM aberta e uma arquitetura neural independente viável para pesquisa (RFDN).

O bloqueio real agora não é falta de ideias de filtro: é a interface privada do plugin e a falta dos fontes/exportador do FBSR. Sem esse contrato, fabricar um manifest ou um conjunto de .sb seria arriscar corrupção de imagem ou crash. Nenhum modelo novo instalável foi produzido nesta auditoria.
