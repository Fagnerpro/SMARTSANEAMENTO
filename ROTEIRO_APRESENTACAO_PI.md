# ROTEIRO DE FALAS — SMART SANEAMENTO v1.3
## Projeto Integrador · SENAI FATESG · Tecnologia em Inteligência Artificial
**Apresentador:** Fagner Vieira | **Duração total:** 15 minutos

---

> **Como usar este roteiro:**
> As falas são guias — não leia literalmente. Fale com naturalidade.
> O tempo por slide é estimado; ajuste conforme o ritmo da banca.

---

## SLIDE 1 — CAPA (1 min)

> *Aguardar o slide aparecer, fazer uma pausa curta antes de começar.*

"Boa tarde a todos. Meu nome é Fagner Vieira e hoje vou apresentar o **Smart Saneamento** — uma plataforma de gestão analítica de saneamento básico, desenvolvida como Projeto Integrador do curso de Tecnologia em Inteligência Artificial aqui no SENAI FATESG.

O projeto surgiu de uma necessidade real: trabalho na Saneago há anos, e vi de perto como a tomada de decisão operacional ainda depende de planilhas manuais, sem nenhuma capacidade preditiva.

Então decidi unir o que aprendi no curso com o que vivo no dia a dia. O resultado é essa plataforma — versão 1.3, com dados reais da Saneago, Machine Learning validado e 96 testes automatizados passando."

---

## SLIDE 2 — O PROBLEMA (1 min)

"Para entender o projeto, preciso contextualizar o problema.

A Saneago atende **224 municípios** no estado de Goiás. O índice de cobertura de água já está em **98,3%** — ótimo resultado. Mas o esgoto ainda está em **75,2%**, e a meta de universalização é 2033. Isso exige planejamento preciso de onde investir.

O grande desafio é que esses dados ficam dispersos em relatórios trimestrais, sem nenhuma ferramenta que analise tendências, projete cenários ou emita alertas automáticos.

A gestão toma decisões importantes sem base quantitativa. É exatamente essa lacuna que o Smart Saneamento resolve."

---

## SLIDE 3 — A SOLUÇÃO (1 min)

"O Smart Saneamento é uma **plataforma web completa**, construída sobre quatro pilares:

Primeiro, **dados reais** — importamos os registros operacionais da Saneago de 2019 até 2026, armazenados no MongoDB Atlas.

Segundo, **Machine Learning** — implementamos cinco algoritmos conforme os objetivos do PI 04, com validação cruzada real.

Terceiro, uma **API REST robusta** com 36 endpoints, autenticação JWT e suporte a API Keys para sensores IoT.

E quarto, um **dashboard interativo** que coloca tudo isso na mão do gestor — gráficos, previsões, alertas de anomalias e simulador de investimentos."

---

## SLIDE 4 — ARQUITETURA TÉCNICA (1,5 min)

"A arquitetura segue três camadas bem definidas.

Na **camada de apresentação** temos o frontend em HTML, CSS e JavaScript com Chart.js — responsivo, com autenticação JWT e painel de controle completo.

Na **camada de negócio** está o coração do sistema: Python 3.12 com Flask, Scikit-learn, NumPy, Pandas, OpenCV e Tesseract OCR. É aqui que rodam os algoritmos de ML, a detecção de anomalias e o processamento de imagens de hidrômetros.

Na **camada de dados** temos o MongoDB Atlas hospedado na AWS em São Paulo — nove coleções, plano gratuito M0, com dados reais da Saneago e acesso compartilhado com os colegas do grupo.

É uma stack moderna, 100% open source e pronta para deploy em cloud."

---

## SLIDE 5 — DADOS REAIS SANEAGO (1 min)

"Um diferencial importante do projeto é que trabalhamos com **dados reais**.

Essa tabela mostra os registros operacionais da Saneago de 2019 a 2026 — 29 registros trimestrais, com índices de cobertura de água e esgoto, população atendida e extensão de rede.

Por exemplo: em 2019 a cobertura de esgoto era de **62,68%**. Hoje, em 2026, chegamos a **75,21%**. Uma evolução de quase 13 pontos percentuais em sete anos.

Esses dados são a base de treinamento de todos os nossos modelos. Nenhum dado sintético nos algoritmos principais — tudo extraído do relatório operacional da empresa."

---

## SLIDE 6 — PI 04 — VISÃO GERAL (1,5 min)

"O Projeto Integrador 04 exigiu a implementação de cinco objetivos de Inteligência Artificial. Vou apresentar cada um rapidamente aqui e detalhar os três principais nas próximas telas.

**O1** — Machine Learning Supervisionado com validação cruzada temporal.
**O2** — Clusterização K-Means com redução de dimensionalidade PCA.
**O3** — Detecção de Anomalias com Isolation Forest, em dois modos de operação.
**O4** — Visão Computacional com OCR para leitura de hidrômetros analógicos.
**O5** — Reprodutibilidade com seed fixa em todos os modelos e geradores.

No total, implementamos **7 novos endpoints** de IA, com **96 testes automatizados** cobrindo todos esses módulos."

---

## SLIDE 7 — O1: MACHINE LEARNING SUPERVISIONADO (2 min)

"O primeiro objetivo foi implementar um modelo supervisionado para **previsão de séries temporais**.

O gráfico mostra o histórico real de 2019 a 2026 — as linhas sólidas — e as projeções do modelo até 2031, marcadas com asterisco.

O modelo escolhido foi a **Regressão Linear com features de lag**, validado com **TimeSeriesSplit de 4 dobras** — técnica específica para séries temporais, que respeita a ordem cronológica dos dados.

O resultado foi excelente: **R² de 0,9644 para água** e **0,9695 para esgoto**. Ou seja, o modelo explica mais de 96% da variação observada nos dados reais.

*(Pausa para deixar o gráfico ser absorvido)*

Importante registrar uma decisão técnica: testamos Random Forest e XGBoost, mas ambos apresentaram R² negativo. Isso acontece porque em séries monotônicas — que só crescem — modelos baseados em árvores têm limitações. A Regressão Linear com lag temporal foi a escolha correta, e os dados confirmam."

---

## SLIDE 8 — O2: CLUSTERIZAÇÃO (1,5 min)

"O segundo objetivo foi **segmentar unidades operacionais** por perfil de eficiência — sem rótulos, sem supervisão.

Aplicamos K-Means com k=4 e usamos PCA para reduzir as dimensões a dois eixos, permitindo visualizar os clusters em um gráfico 2D como esse.

O resultado foram quatro perfis distintos:
- **Alta Eficiência** — pressão estável, baixas perdas
- **Eficiência Média** — indicadores medianos com margem de melhoria
- **Em Expansão** — crescimento de ligações, demanda investimento em rede
- **Crítico** — alta variância de pressão, perda elevada, requer intervenção urgente

Esse tipo de análise permite priorizar onde a Saneago deve agir primeiro — com base em dados, não em intuição."

---

## SLIDE 9 — O3: DETECÇÃO DE ANOMALIAS (1 min)

"O terceiro objetivo foi implementar detecção de anomalias com **Isolation Forest**.

O diferencial aqui foi criar dois modos de operação:

O **Modo A** injeta anomalias de forma controlada nos dados de telemetria — é usado para validar o modelo e alimentar os 96 testes automatizados. Sem ele, não temos como saber se o detector realmente funciona.

O **Modo B** é o modo operacional real: recebe dados sem rótulos e detecta anomalias automaticamente, com taxa de contaminação de 5%.

O gráfico mostra a detecção por tipo — pressão alta, bateria baixa, RSSI fraco, burst noturno e leitura zero. Cada barra empilhada mostra normais em azul e anomalias detectadas em vermelho."

---

## SLIDE 10 — O4: VISÃO COMPUTACIONAL / OCR (1 min)

"O quarto objetivo foi visão computacional: **ler automaticamente hidrômetros analógicos** a partir de imagens.

O pipeline tem cinco etapas: captura da imagem, pré-processamento com OpenCV, detecção do display analógico, extração do valor via Tesseract OCR com PSM 7, e validação com regex e faixas esperadas.

Testamos com imagens sintéticas — 23 casos de teste — e os resultados foram positivos: leitura correta de displays de 5 e 6 dígitos, resistência a ruído gaussiano e rotação leve, e rejeição de leituras fora de faixa.

O endpoint REST está disponível em `POST /api/visao/ler_hidrometro`. A próxima etapa é testar com fotos reais de campo."

---

## SLIDE 11 — DASHBOARD (1 min)

"Tudo isso está disponível nesse **dashboard** — acessível pelo browser, sem instalação.

O gestor faz login, e já vê o gráfico de evolução histórica com as projeções do modelo sobrepostas. Pode alternar para os painéis de clusters, anomalias, OCR e simulador de investimentos.

O header imita o ambiente real da plataforma — com a marca Saneago e o versionamento visível. Os gráficos usam os dados reais que vimos na tabela anterior.

É uma ferramenta que qualquer analista da Saneago consegue usar hoje — sem conhecimento técnico de IA."

---

## SLIDE 12 — RESULTADOS (1 min)

"Antes de encerrar, os números consolidados do projeto:

**96 testes** — pytest, 100% passando. Isso garante que nenhuma alteração quebra o que já funciona.

**36 endpoints REST** — cobrem desde autenticação até todos os módulos de IA.

**9 coleções MongoDB Atlas** — dados organizados por domínio, hospedados na AWS em São Paulo.

**R² de 0,9644 e 0,9695** — modelos supervisionados validados com dados reais.

**29 registros reais** da Saneago — nenhum dado inventado.

O código está público no GitHub: `github.com/Fagnerpros/SMARTSANEAMENTO`."

---

## SLIDE 13 — PRÓXIMOS PASSOS + ENCERRAMENTO (1 min)

"Para versões futuras, planejamos cinco evoluções:

Substituir a Regressão Linear por **redes LSTM** para séries mais longas. Integrar dados do **SNIS** para benchmarking nacional. Testar o OCR com **fotos reais de campo** nos hidrômetros da Saneago. Fazer o **deploy em cloud** com Hostinger VPS. E no horizonte mais longo, um **app mobile** para leituras IoT em campo.

*(Pausa breve)*

Para fechar: o Smart Saneamento nasceu de um problema real, foi construído com dados reais e está sendo apresentado para resolver um desafio real — que é dar ao gestor de saneamento uma ferramenta de inteligência analítica que ele ainda não tem.

Agradeço ao SENAI FATESG pela formação, à Saneago pela disponibilização dos dados operacionais, e a vocês pela atenção.

Estou à disposição para perguntas."

---

## PERGUNTAS FREQUENTES DA BANCA

**"Por que não usou dados de todos os 224 municípios?"**
> "O relatório operacional consolidado da Saneago agrega os dados estaduais trimestralmente. Para dados por município precisaríamos de acesso ao sistema interno GSAN, o que está previsto como próximo passo após validação do MVP."

**"O modelo de ML prevê ou apenas extrapola?"**
> "A Regressão Linear com lag-1 faz extrapolação de tendência — é honesto dizer isso. Para previsão com sazonalidade e variáveis exógenas, o próximo passo é LSTM. Mas o R² de 0,96 em dados reais mostra que a tendência de cobertura é linear o suficiente para que esse modelo seja útil agora."

**"O Isolation Forest foi treinado com dados rotulados?"**
> "Não. O Isolation Forest é não supervisionado por natureza — detecta anomalias pela profundidade de isolamento nas árvores. O Modo A injeta anomalias só para validação dos testes. O Modo B operacional roda sem nenhum rótulo."

**"O sistema está em produção na Saneago?"**
> "Ainda não. É um MVP acadêmico com dados reais. O próximo passo para produção seria validação com a equipe de TI da Saneago, deploy no ambiente deles e integração com o GSAN."

**"Por que MongoDB e não PostgreSQL?"**
> "Os dados de telemetria IoT e os eventos de anomalia têm estrutura variável — campos que mudam conforme o tipo de sensor. O modelo de documento do MongoDB se adapta melhor a isso. Os dados operacionais poderiam ir para PostgreSQL, mas a uniformidade de stack simplificou o desenvolvimento."

---

*Roteiro gerado por USINA I.A. — Fagner Vieira · Junho 2026*
