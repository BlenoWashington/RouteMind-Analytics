# Guia de construção do dashboard no Power BI

> RouteMind Analytics · Rotaluz Distribuição — empresa fictícia, dados simulados.

**Resultado final:** um arquivo `powerbi/RouteMind_Analytics.pbix` com 4 páginas, conectado ao PostgreSQL, com a identidade visual do projeto.

**Arquivos de apoio (na pasta `powerbi/`):**

| Arquivo | Para que serve |
|---|---|
| `tema_routemind.json` | Cores e fontes do RouteMind (paleta validada para daltonismo) |
| `fundos/fundo_pagina_1.png` … `_4.png` | Fundo de cada página: faixa com logo e título (1280 × 720) |
| `medidas_dax.md` | Todas as medidas DAX prontas para copiar |

**Tempo estimado:** 3 a 5 horas, com calma. Faça **uma página por vez** e salve (Ctrl + S) com frequência.

---

## Parte 1 — Preparar os dados

### Passo 1. Atualize as views no banco
A view `vw_entregas` ganhou a coluna `custo_variavel_rateado` (custo da viagem dividido entre as entregas da rota), usada para analisar **custo por região**. No terminal do VS Code:
```powershell
$psql = "C:\Program Files\PostgreSQL\18\bin\psql.exe"
$env:PGCLIENTENCODING = "UTF8"
& $psql -U postgres -d routemind -f sql/03_views/01_criar_views.sql
```
E confirme que as previsões estão gravadas (Etapa 9):
```powershell
python -m src.machine_learning.gravar_previsoes
```

### Passo 2. Conecte o Power BI ao PostgreSQL
1. Abra o **Power BI Desktop** → **Obter dados** → **Mais...** → **Banco de dados PostgreSQL** → **Conectar**.
2. **Servidor:** `localhost` · **Banco de dados:** `routemind` · **Modo:** *Importar* → **OK**.
3. Na tela de credenciais, escolha a aba **Banco de dados**, digite o usuário `postgres` e a **sua senha**, e clique em **Conectar**.
   - Se aparecer um erro sobre **criptografia/SSL**, clique em **OK** quando o Power BI perguntar se quer se conectar **sem criptografia**. Isso é normal para um banco local.
4. No **Navegador**, marque estas 8 tabelas:
   - `logistica.vw_entregas`
   - `logistica.vw_viagens`
   - `logistica.vw_custos_mensais_veiculo`
   - `logistica.previsoes_atraso`
   - `logistica.ocorrencias`
   - `logistica.calendario`
   - `logistica.centros_distribuicao`
   - `logistica.regioes`
5. Clique em **Transformar dados** (não em *Carregar*): vamos fazer um ajuste antes.

### Passo 3. Ajuste no Power Query: período completo
O **Power Query** é o editor de transformação de dados do Power BI. Como dezembro/2026 está incompleto, filtramos para manter só até novembro/2026:
1. Clique na consulta `logistica vw_entregas` → na coluna `data_prometida`, clique na setinha ▼ → **Filtros de data** → **Antes de...** → `01/12/2026` → **OK**.
2. Faça o mesmo na consulta `logistica vw_viagens`, na coluna `data_viagem`.
3. Clique em **Fechar e Aplicar**.

> Esse passo aparece em **Etapas aplicadas**, à direita. O Power Query **grava cada transformação** e a repete sempre que os dados são atualizados.

### Passo 4. Monte o modelo de dados (modelo estrela)
Clique no ícone **Exibição de modelo** (o terceiro na barra à esquerda). O Power BI pode ter criado relações automáticas: **apague as que não estiverem na lista abaixo** (clique na linha → Delete).

Crie as relações **arrastando a coluna de uma tabela até a coluna da outra**:

| De (lado "1") | Para (lado "muitos") | Observação |
|---|---|---|
| `calendario[data]` | `vw_entregas[data_prometida]` | |
| `calendario[data]` | `vw_viagens[data_viagem]` | |
| `calendario[data]` | `vw_custos_mensais_veiculo[mes]` | |
| `centros_distribuicao[id_cd]` | `vw_entregas[id_cd]` | |
| `centros_distribuicao[id_cd]` | `vw_viagens[id_cd]` | |
| `regioes[id_regiao]` | `vw_entregas[id_regiao]` | |
| `vw_entregas[id_entrega]` | `ocorrencias[id_entrega]` | uma entrega pode ter várias ocorrências |
| `vw_entregas[id_entrega]` | `previsoes_atraso[id_entrega]` | o Power BI vai sugerir "um para um": pode aceitar |

Depois, **marque o calendário como tabela de datas**: clique na tabela `calendario` → **Ferramentas de tabela** → **Marcar como tabela de datas** → coluna `data` → **OK**. Isso libera as funções de tempo do DAX (como "mês anterior").

> **Por que modelo estrela?** É o mesmo raciocínio da Etapa 1: tabelas de cadastro (dimensões) no centro filtram as tabelas de movimento (fatos). Um filtro de **CD** ou **região** passa a valer para todos os visuais da página.

### Passo 5. Crie a tabela de medidas
Uma tabela só para as medidas deixa o modelo organizado:
1. **Página Inicial** → **Inserir dados** → nome da tabela: `_Medidas` → **Carregar**.
2. Crie todas as medidas do arquivo `powerbi/medidas_dax.md` **dentro dessa tabela**: clique em `_Medidas` → **Nova medida** → cole → Enter.
3. Acrescente esta, usada nas páginas 2 e 3:
```dax
Custo Rateado Médio por Entrega = AVERAGE ( 'logistica vw_entregas'[custo_variavel_rateado] )
```
```dax
Total Ocorrências = COUNTROWS ( 'logistica ocorrencias' )
```
4. Apague a coluna `Coluna1` que veio junto com a tabela.

### Passo 6. Aplique o tema e o tamanho da página
1. **Exibição** → **Temas** → **Procurar temas** → escolha `powerbi/tema_routemind.json`.
2. Em **Formatar página** (clique numa área vazia da página → pincel de formatação):
   - **Configurações da tela** → **Tipo:** 16:9 (1280 × 720).
   - **Plano de fundo da tela** → **Imagem** → **Procurar** → `powerbi/fundos/fundo_pagina_1.png` → **Ajuste da imagem:** *Ajustar* → **Transparência:** 0%.

Repita o fundo em cada página nova, trocando pelo arquivo da página.

---

## Parte 2 — As 4 páginas

**Grade usada em todas as páginas** (posição em pixels, em **Formatar → Geral → Propriedades**):
- Faixa do topo (já está no fundo): 0 a 67.
- **Filtros (segmentações):** linha em `y = 78`, altura 44.
- **Cartões de KPI:** linha em `y = 132`, altura 86, 6 cartões de largura 198, começando em `x = 16` e a cada 208 px.
- **Gráficos:** de `y = 230` até `y = 708`, com 10 px de espaço entre eles.

**Regras de formatação:**
- Títulos de gráfico como **afirmações**, quando possível ("Contagem concentra os atrasos"), e não só como rótulos ("OTD por CD").
- **Rótulos de dados** ligados nos gráficos de barras (o número ao lado da barra).
- Cores de **semáforo** (verde, âmbar, vermelho) **só** para indicar status, sempre com o número visível.

### Página 1 — Visão Geral da Operação
**Pergunta que responde:** *"Como está o nível de serviço?"*

| Visual | Tipo | Campos | Posição (x, y, largura, altura) |
|---|---|---|---|
| Período | Segmentação (*entre*) | `calendario[data]` | 16, 78, 300, 44 |
| CD | Segmentação (lista suspensa) | `centros_distribuicao[nome_cd]` | 326, 78, 240, 44 |
| Região | Segmentação (lista suspensa) | `regioes[nome_regiao]` | 576, 78, 240, 44 |
| 6 cartões | Cartão | `Total Entregas`, `OTIF %`, `OTD %`, `Taxa de Atraso %`, `Lead Time Médio (h)`, `Custo Logístico Total` | linha dos cartões |
| Evolução do serviço | Gráfico de linhas | Eixo X: `calendario[data]` (hierarquia Ano → Mês); Y: `OTD %`, `OTIF %`, `Meta OTD` | 16, 230, 820, 230 |
| OTD por CD | Gráfico de barras agrupadas | Eixo: `centros_distribuicao[nome_cd]`; Valor: `OTD %` | 846, 230, 418, 230 |
| OTD por região | Barras horizontais | Eixo: `regioes[nome_regiao]`; Valor: `OTD %`; ordem crescente | 16, 470, 620, 238 |
| Volume mensal | Gráfico de colunas | Eixo X: `calendario[data]` (mês); Y: `Total Entregas` | 646, 470, 618, 238 |

**Detalhes:**
- Na linha `Meta OTD`, use **linha tracejada** e cor cinza (Formatar → Linhas → Estilo).
- No **OTD por região**, aplique cor por regra: **Formatar → Barras → Cor → fx → Regras**: abaixo de 0,70 → `#D64545`; de 0,70 a 0,85 → `#F2A541`; acima de 0,85 → `#2E9E5B`.

### Página 2 — Análise de Custos
**Pergunta que responde:** *"Quanto custa a operação e onde está o desperdício?"*

| Visual | Tipo | Campos | Posição |
|---|---|---|---|
| Período, CD | Segmentações | como na página 1 | 16 e 326, 78 |
| 6 cartões | Cartão | `Custo Logístico Total`, `Custo por Entrega`, `Custo por Km`, `Custo Variável`, `Depreciação`, `Variação Custo vs Mês Anterior %` | linha dos cartões |
| Evolução mensal dos custos | Colunas empilhadas | Eixo X: `calendario[data]` (mês); Y: `Custo Variável`, `Custo Fixo`, `Depreciação` | 16, 230, 820, 238 |
| Custo por km por tipo de veículo | Barras horizontais | Eixo: `vw_viagens[tipo_veiculo]`; Valor: `Custo Variável por Km (viagens)` | 846, 230, 418, 238 |
| Custo por região | Barras horizontais | Eixo: `regioes[nome_regiao]`; Valor: `Custo Rateado Médio por Entrega` | 16, 478, 500, 230 |
| Custos por veículo | Tabela | `vw_custos_mensais_veiculo[placa]`, `[tipo_veiculo]`, `Km Rodados`, `Custo Logístico Total`, `Custo por Km` | 526, 478, 738, 230 |

**Detalhes:**
- Na tabela, ordene por `Custo por Km` (decrescente) e ative **barras de dados** em `Custo Logístico Total` (Formatar → Elementos de célula).
- Título sugerido para as colunas empilhadas: *"Picos de janeiro vêm do IPVA, não da operação"*.

### Página 3 — Desempenho Operacional
**Pergunta que responde:** *"Onde e por que a operação perde eficiência?"*

| Visual | Tipo | Campos | Posição |
|---|---|---|---|
| Período, CD, Região | Segmentações | como na página 1 | linha dos filtros |
| 6 cartões | Cartão | `Total Viagens`, `Entregas por Viagem`, `Taxa de Ocupação %`, `Taxa de Ocorrências %`, `Tempo Médio de Transporte (h)`, `Índice de Sucesso %` | linha dos cartões |
| Entregas por região | Barras horizontais | Eixo: `regioes[nome_regiao]`; Valor: `Total Entregas` | 16, 230, 400, 238 |
| Desempenho dos CDs | Tabela | `centros_distribuicao[nome_cd]`, `Total Entregas`, `OTD %`, `OTIF %`, `Taxa de Ocorrências %`, `Lead Time Médio (h)` | 426, 230, 838, 238 |
| Ocorrências logísticas | Barras horizontais | Eixo: `ocorrencias[tipo_ocorrencia]`; Valor: `Total Ocorrências` | 16, 478, 420, 230 |
| Ocupação por tipo de veículo | Colunas | Eixo: `vw_viagens[tipo_veiculo]`; Valor: `Taxa de Ocupação %` | 446, 478, 400, 230 |
| Produtividade dos veículos | Colunas | Eixo: `vw_viagens[tipo_veiculo]`; Valor: `Entregas por Veículo` | 856, 478, 408, 230 |

**Detalhes:**
- Na tabela dos CDs: **Formatar → Elementos de célula → Cor de fundo** em `OTD %`, com as mesmas regras do semáforo da página 1.
- No gráfico de ocupação, adicione uma **linha constante** em 50% (Painel **Análise** → Linha constante), com o rótulo "50%".
- ⚠️ A segmentação de **Região** não filtra os visuais de viagens (uma viagem pode atender várias regiões). Isso é esperado: deixe uma nota de rodapé na página, com uma caixa de texto.

### Página 4 — Inteligência Preditiva
**Pergunta que responde:** *"Quais entregas vão atrasar, e o modelo é confiável?"*

| Visual | Tipo | Campos | Posição |
|---|---|---|---|
| Período, CD, Região, **Nível de risco** | Segmentações | + `previsoes_atraso[classe_risco]` | linha dos filtros (4 de 300 px) |
| 6 cartões | Cartão | `Entregas Analisadas`, `Entregas Alto Risco`, `% Alto Risco`, `Probabilidade Média de Atraso`, `Recall do Modelo`, `Precisão do Modelo` | linha dos cartões |
| Distribuição dos níveis de risco | Colunas | Eixo: `previsoes_atraso[classe_risco]`; Valor: `Entregas Analisadas` | 16, 230, 380, 238 |
| Previsto × realizado | Colunas | Eixo: `previsoes_atraso[classe_risco]`; Valor: `Taxa Real de Atraso` | 406, 230, 380, 238 |
| Regiões críticas | Barras horizontais | Eixo: `regioes[nome_regiao]`; Valor: `% Alto Risco`; ordem decrescente | 796, 230, 468, 238 |
| Atrasos previstos × reais por mês | Gráfico de linhas | Eixo X: `calendario[data]` (mês); Y: `Atrasos Previstos`, `Atrasos Reais` | 16, 478, 620, 230 |
| Lista de prioridades | Tabela | `previsoes_atraso[id_entrega]`, `vw_entregas[nome_regiao]`, `vw_entregas[nome_cd]`, `vw_entregas[sequencia_parada]`, `previsoes_atraso[probabilidade_atraso]`, `previsoes_atraso[status_real]` | 646, 478, 618, 230 |

**Detalhes:**
- **Cores dos níveis de risco** (Formatar → Colunas → Cores → por categoria): Baixo `#2E9E5B`, Médio `#F2A541`, Alto `#D64545`. Ordene o eixo como Baixo → Médio → Alto.
- Na **lista de prioridades**: filtro do visual `classe_risco = Alto` e ordem por `probabilidade_atraso` decrescente.
- No **Previsto × realizado**, o título pode ser: *"No risco Alto, 72% atrasaram de verdade"*. Esse gráfico **valida o modelo** para quem não é da área de dados.
- Na segmentação de período, deixe **abr–nov/2026**: é o período em que as previsões existem.

---

## Parte 3 — Validação e publicação no portfólio

### Passo 7. Confira os números
Com todos os filtros limpos, os cartões devem bater com os KPIs calculados em SQL e Python (`docs/kpis_logisticos.md`):

| Medida | Valor esperado |
|---|---|
| Total Entregas | 38.336 |
| OTD % | 77,7% |
| OTIF % | 76,2% |
| Custo por Entrega | R$ 490,51 |
| Custo por Km | R$ 2,95 |
| Taxa de Ocupação % | 60,2% |
| Recall do Modelo (página 4) | 82,9% |

Se algum número não bater, a causa mais comum é uma **relação errada** no modelo (Passo 4) ou o **filtro de período** do Power Query (Passo 3).

### Passo 8. Salve e gere as imagens para o GitHub
1. **Arquivo → Salvar como** → `powerbi/RouteMind_Analytics.pbix`.
2. Para cada página, tire um print limpo: **Exibição → Tela inteira**, depois **Windows + Shift + S**, e salve em `images/` como `dashboard_pagina_1.png` … `dashboard_pagina_4.png`. Essas imagens vão para o README e para o post do LinkedIn.

### Passo 9. Salve no GitHub
```powershell
git add .
git commit -m "Adiciona dashboard Power BI com 4 páginas"
git push
```
