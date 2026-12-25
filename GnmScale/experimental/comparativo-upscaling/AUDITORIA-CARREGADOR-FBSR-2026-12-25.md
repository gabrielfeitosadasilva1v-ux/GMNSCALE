# Auditoria do carregador FBSR — 25/12/2026

## Objetivo

Registrar o que foi confirmado diretamente nos assets e no binário `gnmscale_plugin.prx` antes de criar um novo modelo selecionável. Esta auditoria não altera o plugin, o modelo atual nem qualquer componente de Frame Generation.

## Descoberta principal: o plugin contém um motor de manifests

A extração de strings ASCII de `GnmScale/gnmscale_plugin.prx` (1.498.736 bytes; SHA-1 do blob: `e760183ce115508e18641a1a1845e226d4d5885d`) revelou referências concretas a:

- `%s/manifest.json`, `%s/weights.bin` e `%s/%s.sb`;
- carregamento do motor FBSR a partir de manifests;
- mensagens de validação para manifest ausente/malformado, shader ausente, tipo de pass não suportado, pesos ausentes ou tamanho/layout inesperado;
- tipo de pass `conv_fused_residual`;
- parâmetros `weights_float_offset`, `weights_float_count`, `intensity_float_offset` e `intensity_float_count`.

Isso confirma que a pasta de modelo é orientada por manifest e que o runtime valida a estrutura e os assets. Não confirma, por si só, que qualquer manifest arbitrário seja aceito.

## Modelos reais presentes no repositório

| Modelo | Arquivos | Tamanho total | Estrutura confirmada |
|---|---:|---:|---|
| `fbsr3-pico-fidelity-femto/fp16` | 3 | 4.385 B | 1 shader `net_fused.sb`, pesos 672 B, manifest 1.857 B |
| `fbsr-v3/fp16` | 18 | 363.441 B | 16 shaders `.sb`, pesos 101.340 B, manifest 2.373 B |
| `fsr1-rcas/fp16` | 2 | 2.186 B | 1 shader `rcas.sb`, sem pesos; pass `fsr_rcas` |

### Femto

O manifest declara:

- `model=SRNetFemto`, rede fused, um único pass;
- `type=conv_fused_residual`;
- entrada `input_lr`, saída `result`;
- 3 canais de entrada e saída, largura 4, ativação Leaky ReLU;
- grupo de threads 8x8x1;
- 168 floats de pesos/bias no layout declarado (672 bytes FP32);
- região de intensidade de 20 floats, iniciando no offset 148;
- 156 MAC por pixel e zero buffers intermediários.

O arquivo `net_fused.sb` contém o marcador de shader GNM `Shdr` no offset 36. Portanto, não é apenas um HLSL de exemplo: há um shader compilado no pacote.

### FBSR-v3

O manifest declara explicitamente `engine=fbsr3`, 16 kernels e 25.335 floats no arquivo original de pesos (101.340 bytes). O layout GPU declara 5.744 floats. A arquitetura usa contexto por células, MLPs, convoluções e base linear aprendida.

O plugin contém a mensagem de que FBSR-v3 usa os mesmos controles e passes do FBSR-v2, mas troca a base bilinear por uma base linear aprendida. A descrição do plugin diz que isso melhora o comportamento em frames reais (aliasing, ruído e compressão), com um pouco mais de trabalho por pixel. Isso é uma descrição do desenvolvedor embutida no binário, não uma medição independente deste projeto.

### FSR1-RCAS

O manifest identifica corretamente o algoritmo como AMD FidelityFX Super Resolution 1.0 RCAS, uma passagem de sharpening, não uma rede neural nem um modelo IA.

## Regras importantes reveladas pelo plugin

1. O plugin diferencia o caminho FBSR multi-pass do caminho Femto fused.
2. O log do plugin diz que modelos com várias passadas ou FSR não podem usar o caminho "in-place"; nesse cenário, os modelos Femto são os compatíveis com esse caminho específico.
3. O runtime pode recusar um pass com tipo desconhecido.
4. Para FBSR-v2/v3, o runtime verifica o layout de pesos exportado; um layout de outra versão de `export_ps4.py` é explicitamente reportado como incompatível.
5. Os modelos FBSR-v2/v3 têm 19 controles de imagem, separados dos parâmetros de Frame Generation.

## Os 19 controles FBSR identificados em config.ini

`detail`, `sharpen`, `denoise`, `deartifact`, `antialias`, `ao`, `gi`, `reflections`, `bloom`, `shadows`, `highlights`, `clarity`, `exposure`, `contrast`, `saturation`, `vibrance`, `temperature`, `tint`, `gamma`.

O arquivo de configuração informa que a maioria usa faixa 0..1, alguns usam -1..1 e exposição usa -2..2 EV. O valor base atual de intensidade do perfil do usuário continua sendo 1.00; não foi alterado.

## Implicações para o novo modelo

A rota mais promissora para um modelo novo e independente é começar pelo pipeline de FBSR-v3, porque ele já demonstra uma rede multi-kernel aceita pelo runtime e expõe controles para detalhe, nitidez, redução de ruído, anti-aliasing, AO, iluminação, reflexos e gradação.

Entretanto, ainda não temos o código de exportação/treinamento nem os fontes HLSL correspondentes aos 16 shaders FBSR-v3. Copiar os pesos e trocar o nome do modelo não cria uma rede nova. Modificar pesos sem reexportar e validar o layout também pode corromper a saída.

## Próximas tarefas técnicas

- Recuperar/obter do criador os fontes dos kernels e a versão compatível de `export_ps4.py` ou documentação de exportação.
- Auditar o cabeçalho GNM dos 16 shaders FBSR-v3 e verificar a consistência de cada arquivo.
- Reproduzir em ambiente de desenvolvimento o layout de pesos descrito no manifest.
- Treinar/ajustar uma variante visualmente mais natural e exportá-la no formato exato.
- Validar em comparação A/B com o Femto, mantendo a intensidade de referência em 1.00.
- Só então criar `GnmScale/models/<novo-modelo>/fp16/` em branch separada.

## Limites e preservação

- Nenhuma alteração foi feita em `gnmscale_plugin.prx`.
- Nenhuma alteração foi feita em `fbfg-lite4p`, `fbfg-lite4`, `fbfg-lite5`, `fbfg-v5`, configurações de FPS ou Frame Generation.
- Nenhum modelo novo instalável foi produzido nesta etapa.
- Não foi alegado teste no PS4: esta etapa foi análise estática dos assets e strings do plugin.

## Fontes

- Assets do repositório `gabrielfeitosadasilva1v-ux/GMNSCALE`, branch `main`.
- `GnmScale/config.ini` e `GnmScale/profiles/user/CUSA03041/u1.ini`.
- `GnmScale/models/fbsr3-pico-fidelity-femto/fp16/manifest.json`.
- `GnmScale/models/fbsr-v3/fp16/manifest.json`.
- `GnmScale/models/fsr1-rcas/fp16/manifest.json`.
- Strings extraídas estaticamente de `GnmScale/gnmscale_plugin.prx`.


## Nova rota de compilação identificada

Foi encontrada uma ferramenta pública independente, `PS4-OpenGNM/opengnm-psbc`, que converte SPIR-V em containers Shader Binary GNM. A documentação lista suporte legado para PS4 base GFX7 e PS4 Pro GFX8/NEO e oferece compilação de compute shaders. O README também informa testes automatizados para validar a estrutura do binário e CRC32.

Comando documentado para compute shader (o exemplo padrão não define explicitamente o alvo PS4):
```sh
opengnm-psbc -s compute -f input.spv -o output.sb
```

A ferramenta é uma possível ponte para produzir o container `.sb` correto, mas há uma ressalva decisiva: a validação em hardware descrita pelo projeto é de shaders VS+PS; a documentação não afirma validação de compute shader em hardware PS4 real. Além disso, o GnmScale pode exigir convenções de recursos, bindings e metadados específicas que não são resolvidas apenas gerando um `.sb`.

Links:
- https://github.com/PS4-OpenGNM/opengnm-psbc
- https://ps4-opengnm.github.io/opengnm/guides/shaders/
- https://ps4-opengnm.github.io/opengnm/reference/shaderbinary/

### Decisão técnica atual

A próxima prova de conceito deve ser um compute shader mínimo, independente, sem alterar nenhum asset existente: compilar para alvo PS4 GFX7, validar o container com o verificador do projeto, e só depois estudar como mapear seus bindings para o formato de pass que o plugin GnmScale aceita. Não inserir esse shader em `models/` ainda: o manifest do plugin e os bindings GPU precisam ser confirmados primeiro.


## Verificação binária adicional dos shaders

Foi feita leitura dos bytes dos 18 shaders presentes nos três modelos auditados (`fbsr-v3`, Femto e RCAS). Todos os 18 apresentam:

- marcador `Shdr` no offset 36;
- versão de container 7.2;
- tipo de estágio 4 (compute);
- target GPU mode 1 (PS4 base/GFX7).

Os arquivos do FBSR-v3 são 16/16 e os manifests referenciam os 16 nomes correspondentes. O Femto contém seu único shader e o RCAS contém seu shader único. Os pesos também fecham exatamente com os tamanhos declarados: Femto 168 floats FP32 = 672 bytes; FBSR-v3 25.335 floats FP32 = 101.340 bytes.

A leitura do header confirma o container e o estágio/target declarados; não é uma validação de ISA, CRC, bindings ou execução.

Foi adicionado `audit_gnm_assets.py`, um verificador estático reproduzível que checa referências do manifest, presença dos arquivos, header GNM, estágio compute, alvo PS4 base e comprimento dos pesos. Ele não modifica nenhum arquivo de modelo.
