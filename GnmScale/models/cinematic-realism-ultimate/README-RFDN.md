# CINEMATIC REALISM ULTIMATE — RFDN x4 (pesquisa)

Esta pasta contém a documentação do port experimental. O checkpoint oficial RFDN é distribuído no pacote de pesquisa separado, não como modelo instalável.

**Não copie o arquivo `.pth` diretamente para a lista de modelos do GnmScale.** Ele é um checkpoint PyTorch, não um conjunto de shaders `.sb` + pesos `weights.bin` no formato nativo do loader.

A validação confirmou 433.448 parâmetros, 128 tensores e saída ×4 na implementação original. A portabilidade para GnmScale ainda exige shaders Compute GFX7, passes/buffers para RFDB e ESA, conversão de pesos e integração/validação do loader.

Veja `RFDN-PORT-STATUS.md` na pasta experimental para o relatório técnico completo.

Preservados: PRX original, Frame Generation, FPS e modelos existentes.
