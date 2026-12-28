# Árvore genealógica contextual (CFT)
<!-- controls=False edit=False status=False browse=False folder=False undocked=True -->

## Guia de utilização

[English](Help.md) · **Português (Portugal)** · [Ajuda no GitHub](https://github.com/jlmborges/ContextualFamilyTrees/blob/main/source/CFTGramplet/Help-pt_PT.md)

![Gramplet CFT](media/screenshot.png)

## Tutorial em vídeo

[CFT Gramplet – Tutorial em vídeo](https://www.youtube.com/watch?v=nnMIPf5L510)

## Sobre a visualização

A Contextual Family Tree (CFT) é uma representação visual de árvores genealógicas apresentada num artigo científico publicado na revista *Information Visualization* (Borges, 2019). Fornece informação adicional sobre o contexto familiar de cada antepassado.

Ao contrário das representações convencionais de ascendência, a CFT permite analisar visualmente:

- Longevidade individual e comparação da duração de vida entre parceiros
- Dimensão da família e ordem registada dos filhos
- Mortalidade infantil e durante a infância
- Casamento, divórcio e múltiplas famílias
- Repetição de antepassados na árvore genealógica (colapso genealógico)
- Informação genealógica em falta

A visualização pode também ajudar a identificar inconsistências nos dados genealógicos.

### Raiz individual e raiz familiar no CFT

A versão 1.1.0 introduz uma distinção conceptual entre **raiz individual (*individual root*)** e **raiz familiar (*family root*)**, em consonância com o modelo de dados do Gramps.

Na raiz individual, a representação é centrada no indivíduo e na sua ascendência, independentemente das famílias que constituiu. Não são representados os filhos, uma vez que estes estão associados a famílias e não diretamente ao indivíduo. Os indicadores laterais assinalam todas as famílias registadas.

Na raiz familiar, a representação inclui os membros da família selecionada, os respetivos filhos e a sua ascendência. A família pode ser constituída por um casal ou ter apenas um progenitor registado. Neste último caso, mantém-se a representação centrada, utilizando toda a largura disponível para apresentar a ascendência.

Esta distinção permite preservar o conceito original do CFT, baseado na representação do contexto familiar dos antepassados, e introduzir uma representação verdadeiramente individual, sem ambiguidades nem necessidade de acrescentar novos símbolos gráficos.

A opção **Ativar raízes de uma só pessoa** (*Enable single-person roots*) permite ativar estas formas de representação, mantendo disponível o comportamento original do CFT por defeito.

### Relações biológicas e não biológicas no CFT

A versão 1.1.0 alarga a representação do CFT às relações não biológicas, permitindo incluir diferentes contextos familiares, como a adoção, o acolhimento e as famílias recompostas.

A distinção gráfica entre relações biológicas e não biológicas é estabelecida através da utilização de setas tracejadas nas ligações entre gerações e de hachuras diagonais nos símbolos dos filhos. Uma relação parental é classificada como biológica apenas quando a relação do filho com todos os progenitores identificados é biológica. Basta que uma dessas relações seja não biológica ou desconhecida para que seja utilizada a simbologia não biológica. A utilização de uma simbologia comum aos diferentes tipos de relação permite preservar a simplicidade e a legibilidade do desenho.

Quando um indivíduo pertence a mais do que uma família parental, é necessário selecionar aquela que será utilizada para representar a sua ascendência. Para esse efeito, são disponibilizados três critérios: prioridade às famílias biológicas, prioridade às famílias não biológicas ou respeito pela ordem definida no Gramps. Em cada caso, é selecionada a primeira família elegível de acordo com o critério escolhido.

As relações do tipo *Sponsored* e *None* não são consideradas elegíveis para a seleção parental. Contudo, uma família permanece elegível quando pelo menos um dos progenitores identificados tem outro tipo de relação. As relações do tipo *Unknown* são consideradas elegíveis, uma vez que a natureza da relação parental pode simplesmente não estar documentada.

Esta abordagem permite representar diferentes estruturas familiares, sem alterar o princípio fundamental do CFT de apresentar uma única família parental por indivíduo. Evita-se, assim, o aumento da complexidade estrutural e visual da árvore, preservando a coerência do desenho original.

## Primeiros passos

Uma árvore genealógica contextual (CFT) representa um casal de raiz e os seus antepassados no contexto das respetivas famílias. Cada família é representada pelo casal e pelos seus filhos, permitindo observar a duração de vida dos dois membros do casal, a relação entre ambos, a dimensão da família e a posição de cada antepassado entre os seus irmãos.

- Selecione um indivíduo na vista de Indivíduos, Relações ou Gráficos. A CFT apresenta a primeira família elegível do indivíduo selecionado, seguindo a ordem registada no Gramps.
- A lista pendente inclui as famílias de ambos os membros do casal de raiz. Escolha outra família para apresentar a respetiva CFT.
- Selecione o número de gerações de antepassados a apresentar. A CFT permite apresentar o casal de raiz e até seis gerações de antepassados, embora se recomendem quatro ou menos gerações de antepassados para facilitar a leitura.
- Durante a preparação de uma nova CFT, é apresentada uma barra de progresso. A leitura é interrompida quando uma nova seleção substitui o pedido em curso.
- Utilize **Abrir janela** para explorar a CFT numa janela independente de maiores dimensões.

## Explorar a árvore

- Utilize a roda do rato para ampliar ou reduzir a visualização. Arraste a árvore para a deslocar ou utilize as teclas direcionais quando o diagrama ampliado tiver o foco do teclado (clique no diagrama ou amplie com a roda do rato para lhe dar o foco). Utilize **Ajustar à janela** para voltar à vista completa. Na janela independente, o ícone Ajustar à janela encontra-se junto à referência bibliográfica no rodapé.
- Clique num indivíduo ou no símbolo de um filho para consultar os seus dados. Enquanto o painel estiver aberto, um contorno mais espesso destaca todas as ocorrências do indivíduo na CFT, incluindo os símbolos dos filhos. O painel apresenta os dados pessoais, os progenitores representados na CFT e a relação registada com cada um deles. Lista também todas as famílias constituídas pelo indivíduo, pela ordem definida no Gramps, indicando o parceiro, o tipo de relação e, quando disponíveis, a data e o local do casamento. O painel disponibiliza as seguintes opções:
  - **Editar indivíduo:** abre o editor de indivíduos do Gramps numa janela separada. A CFT é atualizada automaticamente após gravar as alterações no editor.
  - **Definir como raiz da CFT:** apresenta a CFT do indivíduo selecionado.

![Painel de informação com a opção de raízes de uma só pessoa ativada](media/PersonDetails.png)

- Prima Esc ou comece a arrastar a árvore para fechar o painel.
- Faça duplo clique num indivíduo para apresentar a sua CFT, mantendo a família representada quando elegível. Se não for possível, é apresentado um aviso sem alterar a CFT atual.
- Utilize o histórico de navegação do Gramps para voltar a um indivíduo anteriormente selecionado.

Por defeito, a CFT apresenta uma família na raiz. Quando o indivíduo selecionado não tem parceiro registado, o casal parental elegível é apresentado na raiz e o indivíduo é destacado entre os filhos.

![Elizabeth Smith destacada entre os irmãos](media/RootWithoutPartner.png)

*Esta opção está disponível apenas para indivíduos sem parceiro registado. Elizabeth Smith aparece destacada entre os irmãos. Com os pais de Elizabeth como casal de raiz, a árvore mostra mais uma geração de antepassados do que a representação com raiz individual, para o mesmo número de gerações configurado.*

Em **Definições → Apresentação**, selecione **Ativar raízes de uma só pessoa**. No painel de informação, a opção **Definir como raiz da CFT** é substituída pelas seguintes opções:

- **Definir como raiz familiar:** selecione uma família na lista pendente para apresentar os respetivos filhos. Esta opção está disponível quando o indivíduo constituiu pelo menos uma família, incluindo uma família monoparental.
- **Definir como raiz individual:** apresenta o indivíduo e a sua ascendência. A lista de seleção da família fica desativada.

Os exemplos seguintes ilustram as duas representações para o mesmo indivíduo.

![Raiz familiar](media/FamilyRoot.png)

*James Smith e Mary Johnson como raiz familiar.*

![Raiz individual](media/IndividualRoot.png)

*James Smith como raiz individual.*

Estas escolhas aplicam-se ao indivíduo selecionado sem alterar as definições globais. Mantêm-se ao alterar o número de gerações e deixam de se aplicar ao navegar para outro indivíduo.

## Compreender a visualização

Abra a **Legenda** para interpretar os símbolos. Utilize a roda do rato ou os botões +/− para ampliar ou reduzir. Depois de ampliar, arraste ou utilize as teclas direcionais quando a legenda tiver o foco do teclado. **Ajustar à janela** volta a mostrar a legenda completa a 100%. A árvore conserva a sua ampliação e posição.

![Legenda da CFT](media/Legend.png)

- A altura das caixas representa a duração de vida dos indivíduos.
- As caixas tracejadas indicam a falta de informação sobre a duração de vida.
- Os pontos indicam a ausência da data de nascimento ou de morte.
- Um intervalo registado para a data de nascimento ou morte é apresentado com os dois anos (p. ex., 1800–1810, ou 1800–10 quando o espaço é reduzido e ambos os anos pertencem ao mesmo século). A data original completa permanece disponível no painel de informação do indivíduo.
- As alianças representam casamentos e as alianças riscadas representam divórcios. As linhas por baixo das alianças indicam as respetivas datas, quando conhecidas.
- As marcas nas laterais das caixas dos indivíduos indicam outras famílias, incluindo as que não têm parceiro identificado. Respeitam a ordem do Gramps, independentemente das datas dos casamentos. Na raiz exclusivamente individual, indicam todas as famílias constituídas, sem uma família selecionada.
- Os símbolos dos filhos seguem a ordem registada no Gramps, independentemente das datas de nascimento.
- Os símbolos dos filhos fornecem informação sobre filhos, parceiros e descendentes, bem como sobre a mortalidade infantil e durante a infância.
- As barras de altura reduzida indicam óbitos registados antes dos 5 anos ou entre os 5 e os 17 anos.
- A hachura diagonal no símbolo de um filho indica uma relação não biológica com pelo menos um dos progenitores identificados.
- Um pequeno triângulo cinzento a apontar para cima, sobre um indivíduo da última geração, indica que existe pelo menos um progenitor registado na base de dados, para além das gerações apresentadas.
- Uma seta parte do símbolo de um filho e aponta para a caixa que representa esse mesmo indivíduo. Quando um casal surge em vários ramos, é desenhado uma só vez e as setas convergem para essa posição.
- As setas contínuas indicam relações biológicas com todos os progenitores identificados. As setas tracejadas indicam que pelo menos uma dessas relações está registada no Gramps com um tipo diferente de Nascimento, incluindo Desconhecida.

As datas estimadas e os pressupostos sobre a duração de vida são utilizados apenas para efeitos de visualização e não alteram os registos do Gramps.

## Definições

A janela de **Definições** permite personalizar o aspeto da CFT, incluindo nomes, tamanhos de letra, linhas, setas, cores e a informação apresentada.

Passe o ponteiro do rato sobre cada opção para consultar uma breve explicação.

### Apresentação

![Definições: separador Apresentação](media/SettingsDisplay.png)

- **Tipo de letra:** utiliza, por defeito, o tipo de letra da interface do Gramps. Desmarque a opção predefinida do Gramps e clique no nome do tipo de letra para pesquisar e selecionar outro tipo de letra instalado. O tipo de letra selecionado é utilizado na CFT, na legenda e nas exportações.
- **Abreviar palavras com mais de (caracteres)** (4–30, valor predefinido 25): define o comprimento a partir do qual as palavras são abreviadas para quatro caracteres e um ponto. Nas gerações 0 e 1, as palavras completas podem ser mantidas quando cabem na caixa. O texto que não cabe é truncado com reticências.
- **Ordenação das famílias parentais:** determina a família parental selecionada quando um indivíduo pertence a mais de uma família parental. Estão disponíveis três opções:
  - **Pais biológicos primeiro** (valor predefinido)
  - **Pais não biológicos primeiro**
  - **Ordem das famílias parentais no Gramps**

  É selecionada a primeira família elegível segundo o critério escolhido. Em cada categoria, respeita-se a ordem registada no Gramps. Excluem-se da seleção parental as famílias em que todos os progenitores identificados têm uma relação do tipo Apadrinhado (*Sponsored*) ou Nenhuma (*None*) com o filho. Esta definição aplica-se a todas as gerações.

- **Ativar raízes de uma só pessoa:** permite apresentar indivíduos e famílias monoparentais na raiz, como descrito em *Explorar a árvore*. Esta opção está desativada por defeito.
- **Usar as cores de sexo do Gramps** (Apresentação) aplica a paleta ativa do Gramps às caixas dos indivíduos, aos símbolos dos filhos e às alianças.

**Call Name:** quando este campo do nome principal está preenchido no Gramps, é usado em lugar dos nomes próprios nos rótulos e no título da CFT. Um *Call Name* composto é tratado como uma unidade e pode ser abreviado para caber na caixa. Se o campo estiver vazio, são usados os nomes próprios registados. A mesma regra aplica-se ao filho destacado quando o casal de raiz é o dos seus pais.

### Geometria e datas

![Definições: separador Geometria e datas](media/SettingsGeometry.png)

- **Fator de largura das caixas** (0,5–3,0, valor predefinido 1,0): ajusta a largura das caixas dos indivíduos sem alterar a sua altura, o tamanho de letra ou os símbolos dos filhos. O aumento é limitado separadamente em cada geração pelo espaço horizontal disponível e reduzido quando o alargamento provocaria sobreposições com caixas de outras gerações.
- **Curvatura das setas curtas / Curvatura das setas longas** (0–2,5, valor predefinido 1,0). Uma ligação de um casal parental na sua posição habitual, à esquerda ou à direita, utiliza sempre a curvatura das setas curtas. Uma ligação deslocada utiliza a curvatura das setas longas apenas quando a sua extensão horizontal excede quatro larguras da caixa individual de destino. As restantes ligações, incluindo as mais curtas dentro da mesma geração representada, utilizam a curvatura das setas curtas.
- **Deslocamento X / Y das setas longas diretas** (−1 a +1, valor predefinido 0). Estes controlos deslocam o segundo ponto de controlo de uma **seta longa direta**, depois de calculada a trajetória automática. Um X positivo afasta o ponto da caixa de destino pelo lado de chegada. Uma unidade em X corresponde à largura do casal de destino. Um Y positivo sobe o ponto e uma unidade em Y corresponde à altura da caixa de geração. Valores negativos deslocam o ponto no sentido oposto. O ajuste modifica a curva junto à chegada e pode fazê-la passar sobre um rótulo. Reponha os dois deslocamentos a zero para recuperar a trajetória automática.
- **Afastamento horizontal / vertical das setas de retorno** (0–2,5, valor predefinido 1,0). Numa **seta longa que faz uma curva de retorno** para entrar na caixa de destino, estes fatores ajustam separadamente a amplitude horizontal e vertical da curva junto à chegada. O valor 1 mantém a amplitude de referência. Quando ambos estão a zero, a ponta acompanha a direção da curva à chegada à caixa.
- **Deslocamento X / Y das setas longas de retorno** (−1 a +1, valor predefinido 0). Deslocam independentemente o segundo ponto de controlo das setas longas de retorno após a aplicação dos afastamentos de retorno. Um X positivo afasta o ponto pelo lado de chegada (uma unidade corresponde à largura do casal de destino); um Y positivo sobe o ponto (uma unidade corresponde à altura da caixa de geração). Valores negativos deslocam o ponto no sentido oposto. Os deslocamentos das setas diretas não afetam as setas de retorno. Zero repõe a posição automática. Os ajustes manuais podem introduzir sobreposições com rótulos.
- **Anos por caixa de geração:** controla a escala temporal da visualização. Aumentar este valor reduz a altura das caixas que representam a duração de vida e distribui o espaço libertado entre as gerações, mantendo as margens exteriores.
- **Longevidade máxima presumida (anos):** define a idade acima da qual se presume que um indivíduo sem óbito registado já faleceu. O valor predefinido é de 95 anos.

### Anotação

![Definições: separador de anotação](media/SettingsAnnotation-pt_PT.png)

**Anotação:** permite acrescentar texto à visualização e definir a sua posição, largura e tamanho de letra. A coordenada Y aumenta de baixo para cima. A anotação é uma definição global e não está associada a uma árvore genealógica ou a um indivíduo específico.

### Guardar e repor definições

**Repor valores predefinidos** repõe apenas as definições visuais numéricas. Mantém as caixas de seleção, o tipo de letra, a ordenação das famílias parentais, o texto da anotação e o modo automático/manual da escala temporal; a escala manual regressa ao valor numérico predefinido.

Selecione **Aceitar** para guardar as definições em todas as vistas ou **Cancelar** para descartar as alterações.

As definições são partilhadas entre as vistas de Indivíduos, Relações e Gráficos e guardadas entre sessões.

## Exportar a visualização

Utilize **Gravar como…** no gramplet para exportar a CFT completa nos formatos PNG, JPG ou PDF vetorial, independentemente do nível de ampliação da visualização.

Estão disponíveis três opções de exportação:

- **Papel (impressão):** formatos de papel normalizados para impressão.
- **Ecrã (16:9):** formato panorâmico.
- **Personalizado:** dimensões definidas pelo utilizador.

Para imagens raster com dimensões físicas, a resolução pode ser definida entre 200 e 1200 DPI, sendo 300 DPI o valor predefinido. As dimensões resultantes e os megapixéis são apresentados antes de gravar.

Quando as dimensões são indicadas em píxeis, a imagem é exportada com as dimensões exatas introduzidas, independentemente da resolução definida em DPI.

As exportações em PDF vetorial são independentes da resolução.

O nome de ficheiro sugerido inclui o nome da árvore genealógica, os nomes abreviados dos indivíduos selecionados, o número de gerações e o formato de exportação.

A exportação inclui a árvore e, quando visíveis, o título, o rodapé e a anotação. A legenda abre numa janela própria.

## Leituras complementares e exemplos

**Contextual Family Tree Visualization Design**

[Universidade do Porto – página do projeto CFT](https://pages.up.pt/~up211706/cft/contextual-family-tree.html)

**Carlos II de Espanha – estudo de caso**

[Revealing Information – artigo no blogue](https://revealinginformation.blogspot.com/2023/11/charles-ii-of-spain-analysis-of-his.html)

**Referência científica**

Borges, J. (2019). A contextual family tree visualization design. *Information Visualization*, 18(4), 439–454.

[Ler o artigo científico (DOI)](https://doi.org/10.1177/1473871619845095)

*Texto de ajuda de José Luís Cabral de Moura Borges, transferido para Markdown por Claude AI (Anthropic), traduzido para português com assistência do ChatGPT.*
