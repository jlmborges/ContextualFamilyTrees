# Árvore genealógica contextual (CFT)

[README.md](README.md) ● [English](Help.md) ● [DEVELOPMENT.md](DEVELOPMENT.md)

![Gramplet CFT](media/screenshot.png)

## Sobre a visualização
A Contextual Family Tree (CFT) é uma representação visual de árvores genealógicas apresentada num artigo científico publicado na revista *Information Visualization* (Borges, 2019), que fornece informação adicional sobre o contexto familiar de cada antepassado.

Ao contrário das árvores de antepassados convencionais, a CFT permite analisar visualmente:
- A longevidade dos indivíduos e a comparação da duração da vida dos cônjuges
- A dimensão das famílias e a ordem de nascimento dos filhos
- A mortalidade infantil e durante a menoridade
- Casamentos, divórcios e casamentos múltiplos
- Indivíduos que surgem mais do que uma vez na árvore genealógica (colapso genealógico)
- Informação genealógica em falta

A visualização também pode ajudar a identificar potenciais inconsistências nos dados genealógicos.

## Primeiros passos
- A CFT está organizada em torno de casais. Tanto o casal de raiz como os casais de antepassados têm de ter ambos os membros identificados na árvore genealógica. As famílias com apenas um progenitor conhecido não são representadas. Não é necessário existir um registo de casamento.
- Apenas são representadas relações biológicas entre pais e filhos (tipo de relação Nascimento no Gramps). Um filho é apresentado num casal apenas quando ambos os membros estão identificados como progenitores biológicos. As relações adotivas, de enteados e de tipo desconhecido são excluídas. O símbolo de descendência indica a existência de filhos biológicos conhecidos, mesmo quando apenas um progenitor biológico está registado. Se existirem vários casais de progenitores biológicos, é dada preferência à família principal biológica na representação dos antepassados; caso contrário, utiliza-se a primeira família biológica completa.
- Nas vistas de Pessoas, Relações ou Gráficos, selecione um indivíduo no Gramps e escolha um casal na lista pendente. Os casais e os dados dos casamentos são ordenados pela data de casamento registada; os casamentos sem data aparecem no fim, pela ordem dos registos no Gramps.
- Defina o número de gerações de antepassados. A geração 0 corresponde ao casal de raiz. Por predefinição, são apresentadas duas gerações de antepassados (três níveis, incluindo a raiz). É possível apresentar até seis gerações de antepassados, mas recomenda-se um máximo de quatro (cinco níveis, incluindo a raiz) para garantir a legibilidade. As linhas tornam-se mais finas nas gerações mais distantes.
- Abrir janela apresenta uma vista independente e ampliável da mesma CFT, sincronizada com o casal de raiz, o número de gerações e as definições do gramplet. Cada vista tem o seu próprio zoom e deslocamento. Fechar a janela não altera a vista integrada.

## Explorar a árvore
- Utilize a roda do rato sobre a árvore para ampliar ou reduzir em torno do ponteiro, ou utilize +/−. Arraste com o botão esquerdo do rato para deslocar a árvore ampliada. Ajustar à janela repõe a vista completa (100%). A opção Mostrar dicas de interação nas Definições permite ocultar as dicas da área de visualização.
- Clique num indivíduo ou num símbolo de um filho para consultar os seus dados (após o intervalo de duplo clique). Faça duplo clique para navegar diretamente para a respetiva CFT, se existir um casal completo. Caso contrário, a raiz mantém-se. Estas ações funcionam na vista integrada e na janela independente.
- Editar indivíduo abre o editor nativo do Gramps sem alterar a raiz da CFT. Ao gravar, a CFT é atualizada, incluindo a janela independente, se estiver aberta. Se a raiz continuar disponível, são mantidos o zoom e o deslocamento da vista integrada.
- Definir como raiz da árvore seleciona o indivíduo e apresenta a respetiva CFT, se existir um casal completo. Utilize o histórico de navegação do Gramps para voltar a um indivíduo anteriormente selecionado.

## Definições e legenda
- As Definições estão organizadas nos separadores Apresentação, Geometria e datas e Anotação. Permitem configurar o tamanho dos textos dos indivíduos (independentemente do título), a abreviatura dos nomes, a espessura das linhas, a curvatura das setas curtas e longas, a folga de chegada das setas de retorno, o tamanho das pontas das setas (fator de referência 1,0), a opacidade das alianças, o tamanho dos pontos de datas em falta (fator de referência 1,0), as cores, o título, as datas, as idades e as marcas de casamentos anteriores e posteriores. O separador Anotação permite adicionar texto opcional com várias linhas, também incluído nas exportações, com um fator próprio de tamanho de letra (1,0 por predefinição). As âncoras X e Y definem a posição do canto superior esquerdo do bloco de texto, em percentagem a partir da esquerda e do topo da figura (1,5% e 75% por predefinição). O texto, alinhado à esquerda, desenvolve-se para baixo, com largura configurável (10–50% da largura da figura, 30% por predefinição). As linhas longas são quebradas automaticamente sem reduzir o tamanho de letra. O bloco é ajustado aos limites da figura e fica acima do rodapé, sem alterar o tamanho de letra. Se o texto não couber, as reticências assinalam a parte omitida. Escolha a posição e o comprimento do texto de forma a evitar a sobreposição com a árvore. Deixe o campo vazio para ocultar a anotação. Passe o rato sobre cada parâmetro para ver a respetiva explicação. As setas longas percorrem horizontalmente pelo menos 18% da largura normalizada da árvore, independentemente do zoom. A folga de retorno afeta apenas a chegada das setas pelo lado oposto. Repor valores predefinidos repõe as definições visuais, incluindo as cores originais da CFT.

![Definições: Apresentação](media/SettingsDisplay.png)

- **Usar as cores de sexo do Gramps** (Geometria e datas): desmarcada por predefinição, utiliza as cores originais do artigo CFT. Quando marcada, utiliza as cores de preenchimento para indivíduos do sexo masculino, feminino e desconhecido do esquema ativo do Gramps (cores de pessoas vivas, independentemente do estado vital). A mesma paleta aplica-se à árvore, à legenda e às exportações. O fundo permanece branco.

![Definições: Anotação](media/SettingsAnnotation.png)

- Anos por caixa de geração: o modo automático (pelo menos 100 anos) é a opção predefinida. Selecione um valor numérico para definir manualmente a escala. Aumentar o intervalo temporal reduz proporcionalmente a altura das caixas de duração de vida em toda a CFT, o que pode evitar sobreposições em casais com diferenças de idade invulgares. Esta opção não altera a longevidade presumida, as datas estimadas ou os símbolos relativos aos filhos.
- Longevidade máxima presumida (anos): 95 por predefinição. Se não existir um evento de óbito registado e a idade conhecida ou estimada ultrapassar este limite, o indivíduo é representado como falecido, com a extremidade da caixa pontilhada para indicar uma estimativa. Esta opção nunca altera os registos genealógicos.
- Os filhos sem registo de óbito, cônjuge ou companheiro, nem descendentes são considerados vivos até à longevidade máxima presumida. Acima dessa idade, ou se existir um registo de óbito sem data, o evento pessoal datado mais recente (por exemplo, crisma, residência ou profissão) determina a idade mínima conhecida. Sem ano de nascimento ou informação suficiente, é utilizado o triângulo que indica ausência de notícias posteriores. Uma barra completa representa um filho presumivelmente vivo, com última informação de vida conhecida ou falecido na idade adulta, independentemente da idade em que foi registada a última informação de vida. As barras de altura reduzida são reservadas a óbitos registados antes dos cinco anos ou durante a menoridade (dos 5 aos 17 anos). Os símbolos de cônjuge ou companheiro, descendentes e antepassado direto mantêm a prioridade. Os eventos póstumos são excluídos.
- O número de gerações, as definições visuais e as preferências de exportação são partilhados entre as vistas de Pessoas, Relações e Gráficos e guardados entre sessões. A seleção da raiz, o zoom e o deslocamento são independentes em cada vista.
- Utilize a Legenda para interpretar os elementos gráficos. As alianças indicam um casamento registado; as alianças cruzadas indicam um divórcio registado. Uma linha horizontal contínua indica uma data de casamento conhecida; uma linha horizontal tracejada indica uma data de divórcio conhecida. Uma marca no bordo exterior da caixa de um indivíduo acima do nível do casamento indica um casamento anterior; abaixo desse nível, indica um casamento posterior. Cada marca representa um casamento adicional. A mesma ordenação por data aplica-se a estas marcas; nos casamentos sem data, a posição relativa é uma convenção e não uma prova da ordem cronológica.

![Legenda da CFT](media/Legend.png)

## Exportar a visualização
- Gravar como… exporta a CFT atual completa, independentemente do zoom e do deslocamento, nos formatos PNG, PDF vetorial ou JPG. Esta opção também está disponível na janela independente.
- A exportação é sempre em formato horizontal. O nome sugerido inclui o formato de papel (por exemplo, `_A3`) ou as dimensões (por exemplo, `_1920x1080px` ou `_420x297mm`). É atualizado ao mudar o formato, exceto se editar o nome manualmente. Nas dimensões personalizadas, a largura deve ser superior à altura.
- Escolha Papel (impressão) para utilizar os formatos de papel do Gramps e definir as dimensões físicas e a resolução (DPI), Ecrã (16:9) para formatos predefinidos ou dimensões personalizadas em pixéis, ou Personalizado. O tamanho de letra da exportação é independente do tamanho na vista do ecrã; o tamanho do título e as cores são partilhados com as Definições. O título automático é o mesmo da vista de pré-visualização. Utilize Mostrar título nas Definições para o incluir ou ocultar. Ocultar o título permite utilizar mais espaço vertical para a árvore. A opção Mostrar nome da árvore e data de criação inclui, de forma independente, um rodapé no canto inferior direito com o nome da árvore genealógica de origem e a data de criação da figura (AAAA-MM-DD). Na exportação é utilizada a data efetiva da exportação. A referência ao artigo surge centrada abaixo da pré-visualização e não é incluída nas figuras exportadas.

## Leituras complementares e exemplos
### Contextual Family Tree Visualization Design
Descrição da representação visual e exemplos com dados genealógicos reais e hipotéticos.

[Universidade do Porto – página do projeto CFT](https://pages.up.pt/~up211706/cft/contextual-family-tree.html)

### Carlos II de Espanha – estudo de caso
Exemplo prático de utilização de uma CFT para explorar e interpretar relações familiares complexas.

[Revealing Information – artigo no blogue](https://revealinginformation.blogspot.com/2023/11/charles-ii-of-spain-analysis-of-his.html)

### Referência científica
Borges, J. (2019). A contextual family tree visualization design. *Information Visualization*, 18(4), 439–454.

[Ler o artigo científico (DOI)](https://doi.org/10.1177/1473871619845095)

*Texto de ajuda de José Luís Cabral de Moura Borges, transferido para Markdown por Claude AI (Anthropic), traduzido para português com assistência do ChatGPT.*
