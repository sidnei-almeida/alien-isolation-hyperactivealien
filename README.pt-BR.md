<p align="center">
  <img src="assets/banner.jpg" alt="HyperActive Alien: mod de Alien: Isolation. Imparável, imprevisível, caótico." width="100%">
</p>

<h1 align="center">HyperActive Alien</h1>

<p align="center">
  <b>O Alien não tira mais folga.</b><br>
  Um mod de Alien: Isolation que leva o Xenomorfo aos trechos da história em que o jogo te deixa andar em paz.
</p>

<p align="center">
  <img alt="Status: beta" src="https://img.shields.io/badge/status-beta-e3c86b">
  <a href="https://github.com/sidnei-almeida/alien-isolation-hyperactivealien/actions/workflows/check.yml"><img alt="Verificações" src="https://github.com/sidnei-almeida/alien-isolation-hyperactivealien/actions/workflows/check.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="Licença: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="Plataformas" src="https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20(Proton)-555">
  <img alt="Jogo" src="https://img.shields.io/badge/Alien%3A%20Isolation-Steam-171a21">
</p>

<p align="center"><a href="README.md">🇺🇸 Read in English</a></p>

---

Quem joga Alien: Isolation por tempo suficiente aprende o ritmo dele. Alguns trechos são do Alien: o hospital, a
Galleria à noite. Depois vêm as tarefas: religar a energia na estação de trânsito, esperar um trem, ir
até a torre de comunicações. O roteiro não coloca o Alien ali, então você só anda. Quando você percebe isso, a tensão acaba.

**O HyperActive Alien acaba com essas folgas.** Em quatro missões, o Alien entra nos dutos quando
algo acontece na história, deixa você ouvir ele, e desce quando te percebe ou quando o timer do próprio jogo
acaba. Antes de uma cena roteirizada, ele volta para os dutos e vai embora. É o Alien do próprio jogo: mesmos dutos,
mesmos sons, mesmas animações.

**No Pesadelo ele também fica mais ousado, em todas as missões.** Ele não fica mais nos dutos esperando você fazer
barulho: desce para dar uma olhada, arma armadilha, dá a volta por trás e vem conferir quando te vê de relance.
[O que muda no Pesadelo](#um-alien-mais-ousado-no-pesadelo).

```bash
# Linux (Steam / Proton)
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1 | iex
```

Os dois instaladores acham o jogo sozinhos e, se não acharem, abrem um seletor de pasta. Eles conferem cada
arquivo por SHA-256 antes e depois, e se desfazem com o mesmo cuidado. [Detalhes abaixo](#instalação).

> **Beta.** Toda alteração é gerada e conferida por ferramentas. Os instaladores são testados de ponta a ponta no
> Windows e no Linux, e numa instalação real Steam/Proton junto com o Bay's Overhaul e outros mods. A jogatina de
> cada trecho ainda está em andamento. Se algo parecer estranho,
> [abra uma issue](https://github.com/sidnei-almeida/alien-isolation-hyperactivealien/issues). Desinstalar leva
> segundos.

## Conteúdo

- [Destaques](#destaques)
- [Onde o Alien aparece](#onde-o-alien-aparece)
- [Um Alien mais ousado no Pesadelo](#um-alien-mais-ousado-no-pesadelo)
- [Regras de design](#regras-de-design)
- [Como funciona](#como-funciona)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Jogando](#jogando)
- [Desinstalar](#desinstalar)
- [Solução de problemas](#solução-de-problemas)
- [Compatibilidade](#compatibilidade)
- [Compilando a partir do código](#compilando-a-partir-do-código)
- [Créditos](#créditos)
- [Aviso legal](#aviso-legal)
- [Licença](#licença)

## Destaques

- **Acabou a tarefa tranquila.** Trechos novos com o Alien nas Missões 10, 15 e 17, um Alien bem mais ativo
  na Missão 7, e na Missão 5 ele volta mais cedo depois de levar o Dr. Kuhlman. São justamente as partes calmas da história que ele passa a visitar.
- **Um Alien mais ousado no Pesadelo.** Ficar quieto não é mais garantia: de vez em quando ele desce de um duto perto
  de você, espera em cima de outro, flanqueia mais e vem andando conferir o que viu de relance.
- **Parece do jogo.** Cada Alien começa com um evento da história (a energia voltando, uma porta abrindo, a
  estação tremendo) e usa o módulo de alien de bastidor do próprio jogo, o mesmo do Alien ambiente. Você ouve ele
  nos dutos com o som de spawn original antes de qualquer coisa acontecer.
- **Nunca fica preso com você.** Todo Alien novo tem saída: vai embora antes de cenas roteirizadas, ou quando a
  fase acaba, e nunca é mandado para onde há personagens da história por perto ou conversando. Cutscenes,
  conversas e momentos da história acontecem exatamente como foram feitos.
- **Sempre dá pra despistar.** Muitos desses lugares foram feitos sem pensar no Alien e têm poucos armários, ou
  nenhum. Por isso todo Alien que o mod traz ou acorda ganha um fôlego: depois de mais ou menos um minuto fora dos
  dutos (um minuto e meio onde há armários por perto) ele volta para dentro, e fica lá de 40 a 60 s antes de poder
  sair de novo. Saia da vista dele, fique quieto, e ele vai embora. Mas não por muito tempo.
- **Nada muda na tela.** Nenhum HUD, texto, marcador ou objetivo novo. Quem assiste não percebe que o jogo tem
  mod até o Alien sair de um duto onde nunca saía.
- **Convive com seus mods.** Altera cinco arquivos de script de fase, a árvore de comportamento do Alien e algumas
  configurações dele. O Bay's Overhaul vale para esses Aliens também. Arquivos alterados por outro mod são detectados e deixados em paz.
- **Instalação segura, desinstalação limpa.** São 62 KB de patches de bytes, conferidos por SHA-256 antes e
  depois. A desinstalação devolve os arquivos originais byte por byte. Os arquivos são editados no lugar, então
  os hardlinks de gerenciadores de mods continuam funcionando.
- **Atualiza no lugar.** Rodar o instalador de novo troca uma versão antiga do mod pela atual.
- **Aberto e reproduzível.** As ferramentas que geram os patches estão neste repositório. O `./build.sh` refaz
  tudo a partir dos arquivos do seu jogo e chega exatamente aos bytes publicados.

## Onde o Alien aparece

<p align="center">
  <img src="assets/where.pt-BR.svg" alt="Missões 1 a 19 em linha. Missões 5 e 7: o Alien existente fica mais ativo. Missões 10, 15 e 17: trechos novos com o Alien." width="100%">
</p>

| Missão | Onde | O que acontece | Fôlego | Quando ele vai embora |
|---|---|---|---|---|
| **5 · A Quarentena** | Hospital, depois da morte do Dr. Kuhlman | O Alien que já existe ali troca a configuração *MILD* do hospital pela *MODERATE* do jogo assim que leva o Kuhlman. Ele volta dos dutos mais cedo (9–40 s em vez de 17–60 s com o ajuste recomendado) e para de manter distância de você e do elevador. A revelação e a cena em si não mudam. | — (o Alien do próprio jogo) | Com o elevador, no fim da missão |
| **7 · Sintéticos Seegson** | Depósito do Working Joe, a cena do rapto | O Alien que já existe ali desce com muito mais frequência. O hack na área do depósito não manda mais ele embora; ele entra no timer de *alerta* do jogo. A cena em que ele arrasta um dos sobreviventes não é mais cancelada quando eles ficam hostis a você ou ouvem o Alien primeiro; só um sobrevivente morto antes cancela a cena, e aí ele sai caçando. Depois da cena ele **caça** em vez de voltar direto para os dutos. | 60 s / 60 s | Quando o script da própria missão manda |
| **10 · A Armadilha** | Seegson Galleria → trânsito | Entra nos dutos quando você é mandado para o trem, e espreita enquanto você espera por ele. | 60 s / 60 s | Com a viagem de trem |
| **15 · A Mensagem** | Saguão da Lorenz SysTech, o último trecho da missão | Espreita nos dutos durante todo o caminho até o elevador da torre de comunicações. | 60 s / 60 s | Quando você pega o elevador |
| **17 · Desolação** | Terminal Spaceflight | Entra nos dutos com o primeiro tremor, enquanto a estação desmorona. | 60 s / 60 s | Quando você sai da área |

**Fôlego:** quanto tempo o Alien pode ficar fora dos dutos (depois de descer, ou caçando) antes de ser mandado de
volta, e depois quanto tempo ele fica neles antes de poder sair de novo. Todos esses lugares têm poucos armários,
ou nenhum (a Galleria, o terminal Spaceflight, quase todo o Sintéticos Seegson), então é um minuto para cada lado.
O descanso é tão curto quanto os tempos de duto rápidos com que o mod foi feito (30–60 s, onde
o Bay's Overhaul vem com 90–200 s): é um fôlego, não uma folga. Ele não
larga uma busca no meio: o jogo deixa ele terminar o que está fazendo, e só força a volta depois de mais 45 s. O
trecho da Missão 10 não tem mais caçada: a plataforma do trem é um beco sem saída que você não pode deixar até o
trem chegar.

### Deixados de fora de propósito

| Missões | Por quê |
|---|---|
| 1–3 | Antes da primeira aparição de verdade do Alien. Mostrar ele antes desperdiçaria a melhor revelação do jogo. |
| 5 (San Cristobal, antes do hospital) | A preparação para o hospital. O Alien já domina as missões seguintes. |
| 8 (San Cristobal, Galleria) | Personagens da história por todo lado: a Taylor ferida e o Samuels, sobreviventes, os bandidos na estação do trem. No teste, um Alien ali quebrou as cenas e as conversas deles. Versões antes da 0.2.0 final mexiam nela; o instalador devolve o original. |
| 9 (LV-426) | Uma sequência à parte, em outro lugar. |
| 11–14 (até o ninho) | Na história, o Alien acabou de ser expulso da estação. Trazer ele de volta antes estragaria o que você encontra no reator. |
| 15 (a Anesidora) | Interior de nave, sem a rede de dutos que o Alien de bastidor precisa. A caminhada até a torre de comunicações que fecha a missão tem Alien (veja acima). |
| Todas as outras | O jogo original já dá esse espaço ao Alien. |

## Um Alien mais ousado no Pesadelo

Vale em toda missão com Alien, só na dificuldade **Pesadelo** (*Nightmare*). Tudo é feito com comportamentos do próprio
jogo, e nada disso roda enquanto a história segura o Alien nos dutos.

| O que ele faz | Quando |
|---|---|
| **Desce para dar uma olhada** | Rondando os dutos a 5–14 m de você, às vezes ele desce por um duto ao seu lado ou atrás de você, olha em volta por alguns segundos e sobe de novo. Se te perceber enquanto está embaixo, ataca. No máximo uma vez a cada dois minutos. |
| **Arma uma armadilha** | Em cerca de um terço das vezes em que está nos dutos, ele espera em cima de um, pelo tempo de uma estadia normal. O jogo só fazia isso depois de você espantar ele. |
| **Vem conferir** | Quando te vê de relance a 6–16 m, ele chia, anda devagar até onde te percebeu e olha em volta. No original ele para no chiado. |
| **Flanqueia mais** | Dá a volta pelos dutos para sair atrás de você 60% das vezes, em vez de 20%. |

A armadilha e o flanco continuam sendo liberados conforme o Alien aprende com você, do jeito que o jogo faz.

**Em todas as dificuldades**, onde o Alien está na configuração de *alerta* do jogo (a Missão 6 e a maioria dos trechos
acima), ele desce sozinho depois de 60–120 s nos dutos em vez de 200–400 s, e lá em cima fica a no máximo 30 m de você
em vez de 35 m.

**Com o Bay's Overhaul, no Pesadelo**, ele procura mais perto de você: o Bay's soma 5 m à distância que ele mantém
enquanto procura no chão, e isto volta ao valor do próprio jogo (0–21 m, depois 0–16 m em alerta). A área de busca maior
do Bay's continua.

## Regras de design

O objetivo nunca foi "mais spawns". Foi um Alien que parece ter estado ali o tempo todo. Todo ponto segue as
mesmas regras:

1. **Começa pela história, não por um timer.** A energia volta, uma porta abre, a estação treme, e *aí* ele está
   nos dutos. Causa e efeito, do jeito que o próprio jogo apresenta o Alien.
2. **Ouvido antes de visto.** Ele sempre chega pelos bastidores (os dutos) com o som de spawn do próprio jogo.
   Você recebe o mesmo aviso que o jogo sempre dá.
3. **As regras do jogo decidem quando ele desce.** Se ele te ouvir ou te perceber, ele desce. Senão, o timer de
   alerta do próprio jogo (60–120 s aqui, 200–400 s no original e no Bay's Overhaul) traz ele para fora sozinho. No
   Pesadelo ele também pode descer para uma olhada rápida quando está perto. Nada é forçado num horário.
4. **Sempre tem saída.** Antes de cenas roteirizadas ele recua pela lógica de recuo do próprio jogo, e nada
   sobrevive a uma troca de fase. Ele nunca fica no meio de uma cutscene ou de uma conversa da história, e nunca é
   mandado para onde há personagens da história por perto ou conversando. A Missão 7 é a exceção do próprio jogo:
   ali o Alien e os sobreviventes que ele leva são uma cena que o jogo escreveu.
5. **Sempre dá pra despistar.** Um lugar para onde o jogo nunca mandou o Alien pode não ter onde se esconder.
   Então ele nunca acampa: depois do tempo dele fora dos dutos (o fôlego acima) ele volta para dentro pelo mesmo
   recuo que os scripts do próprio jogo usam, descansa, e só então volta a espreitar. Esconda-se, fique quieto, e
   você recupera o fôlego.
6. **Só ajuste invisível.** Nenhuma mudança que se veja na tela. A interface continua exatamente a original.

## Como funciona

<p align="center">
  <img src="assets/how-it-works.pt-BR.svg" alt="Momento da história, depois espreita nos dutos, desce, caça, volta aos dutos após um minuto fora, e vai embora antes de cenas roteirizadas ou no fim da fase" width="100%">
</p>

Alien: Isolation roda a lógica de cada fase a partir de um grafo de nós guardado em
`DATA/ENV/PRODUCTION/<FASE>/WORLD/COMMANDS.PAK`: composites (missões da história, scripts ambientes, arquétipos)
feitos de entidades ligadas por links. O jogo já traz um arquétipo completo de "Alien de bastidor",
`ARCHETYPES\GAMEPLAY\BACKSTAGEPLAYERDETECTION`. Ele cria o Xenomorfo nos dutos, detecta o jogador e aplica as
configs de IA BACKSTAGEALERT ou BACKSTAGEHOLD. Também cuida do recuo, do despawn e do som de spawn.

O HyperActive Alien usa esse arquétipo de dois jeitos:

- **Aliens novos (Missões 10, 15, 17).** Uma instância desse arquétipo é adicionada ao composite da missão, num
  ponto de spawn que o script ambiente da própria fase já usa. Eventos da história que já existem são ligados às
  entradas dela: `activate` (espreitar), `CancelWithdraw` (caçar) e `withdraw_despawn` (ir embora). Os próprios
  eventos da história também carregam o banco de som `Alien` do jogo, como fazem as missões feitas com Alien. Sem
  ele o Alien fica mudo.
- **Missão 5.** Um `NPC_AlienConfig` (*MODERATE*, uma configuração que a fase já cita) é adicionado ao
  `M09_GET_INTO_HOSPITAL`. Quem dispara é o mesmo bind que já manda o Alien para o duto com o Kuhlman.
- **Missão 7.** Cinco links que já existem em `M11_SAVING_KANE` são redirecionados para outras entradas do
  Alien que já está lá (24 bytes, no lugar).
- **O fôlego, nos quatro.** Dois timers `TriggerDelay` do próprio jogo por Alien. A saída `exited_backstage` do
  arquétipo (ou o começo de uma caçada) dispara o primeiro, e `entered_backstage` para ele. Quando ele acaba, chama
  `withdraw_hide`, o recuo suave: o Alien termina a busca, e só é forçado a voltar depois de mais 45 s. Isso
  também dispara o segundo timer, que chama `unhide` para devolver o Alien ao comportamento normal de bastidor.
  Qualquer coisa da história que mande o Alien embora (despawn, deactivate) ou que traga ele para fora por conta
  própria (caçada, restore) cancela o que estiver pendente. Assim o fôlego nunca traz de volta um Alien que a
  história tirou, e nunca desfaz uma caçada que a história começou.

**Os arquivos de IA do Alien** ficam em `DATA/BINARY_BEHAVIOR` (a árvore de comportamento) e `DATA/ALIENCONFIGS`. Os
movimentos novos são galhos a mais na árvore, feitos só de nós que o jogo já tem, e cada um começa conferindo se a
dificuldade é Pesadelo.

Nos scripts de fase, as tabelas novas vão para o fim do arquivo e o cabeçalho do composite editado passa a apontar para elas. O resto
desses arquivos fica igual byte por byte: por fase, mudam 14–34 bytes e são acrescentados de 1 a 23 KB.

Todo resultado passa pelo `tools/validate.py`: as tabelas continuam ordenadas e sem repetição, as faixas de
instâncias dos composites continuam contíguas, nenhum link aponta para uma entidade que não existe, e só mudam os
composites pretendidos. As notas sobre o formato, as entradas do módulo do Alien e cada edição estão documentadas
em **[docs/REVERSE-ENGINEERING.pt-BR.md](docs/REVERSE-ENGINEERING.pt-BR.md)**.

## Requisitos

- **Alien: Isolation da Steam** (Windows, ou Linux via Proton). O instalador só altera arquivos idênticos byte por
  byte aos da versão final da Steam. Outras lojas podem funcionar se os arquivos forem iguais: aponte o
  instalador para a pasta e ele te diz.
- **Linux:** bash, coreutils e curl, que toda distribuição desktop já tem. Para o seletor de pasta gráfico você
  também precisa do zenity ou do kdialog; sem eles, o instalador pergunta no terminal.
- **Windows:** Windows 10 ou 11, com o Windows PowerShell 5.1 que já vem nele, ou o PowerShell 7.
- **Opcional, recomendado:** [Bay's Alien Isolation Overhaul](https://www.nexusmods.com/alienisolation/mods/16).
  O HyperActive Alien foi feito em cima dele.

## Instalação

Feche o jogo antes. Os instaladores se recusam a rodar com ele aberto.

### Linux (Steam / Proton)

```bash
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash
```

As opções vão depois de `bash -s --`:

```bash
# o jogo está num lugar diferente
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash -s -- --game-dir "/mnt/jogos/SteamLibrary/steamapps/common/Alien Isolation"

# ver o que está instalado, sem mudar nada
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash -s -- --status

# mostrar o que seria feito, sem mudar nada
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash -s -- --dry-run
```

### Windows (PowerShell)

Abra o **PowerShell** (menu Iniciar → digite `PowerShell` → Enter) e cole:

```powershell
irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1 | iex
```

Com opções:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -GameDir 'D:\SteamLibrary\steamapps\common\Alien Isolation'
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -Status
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -DryRun
```

### O que os instaladores fazem

1. **Acham o jogo.** Procuram o `AI.exe` em todas as bibliotecas da Steam: as chaves de registro da Steam e o
   `libraryfolders.vdf` no Windows, e as pastas da Steam nativa, Flatpak e Snap mais o `libraryfolders.vdf` no
   Linux. Se o jogo não estiver lá, **abre um seletor de pasta**: a janela padrão de escolher pasta no Windows, o
   zenity ou o kdialog no Linux, ou uma pergunta no terminal. Você pode escolher a pasta do jogo ou o próprio
   `AI.exe`.
2. **Pegam os dados do patch**, 65 KB deste repositório. Quando rodam de um clone ou de um ZIP baixado, usam a
   pasta `patches/` que vem junto e não precisam de internet.
3. **Conferem cada um dos seis arquivos de fase** (o `COMMANDS.PAK` de SCI_HOSPITALUPPER, SCI_ANDROIDLAB, SCI_HUB,
   HAB_SHOPPINGCENTRE, TECH_HUB e HAB_AIRPORT) por SHA-256:
   - **original:** aplicam o patch no lugar e conferem de novo. Se o resultado não ficar exatamente certo, o
     original volta e a fase é reportada.
   - **já com o HyperActive:** deixam como está.
   - **com uma versão antiga do HyperActive:** voltam ao original (conferido por SHA-256) e aplicam a versão
     atual. O `patches/history.tsv` lista as versões antigas que eles reconhecem. O SCI_HUB (Missão 8) não faz
     mais parte do mod: ali uma versão antiga só volta ao original.
   - **qualquer outra coisa** (outro mod, outra versão do jogo): **não mexem**, e mostram um aviso. As outras
     fases são instaladas mesmo assim.
4. **Fazem o mesmo com cinco arquivos de IA**: a árvore de comportamento (`BINARY_BEHAVIOR/_DIRECTORY_CONTENTS.BML`),
   três configurações do Alien (`ALIENCONFIGS/BACKSTAGEALERT`, `BACKSTAGEHOLD` e `BACKSTAGEHOLD_MILD`) e, só se o
   Bay's Overhaul estiver instalado, a configuração de Pesadelo dele (`DIFFICULTYSETTINGS/IRON.BML`).
5. **Mais nada.** Nenhuma DLL, nenhum ASI loader, nenhum arquivo novo, nenhuma cópia de backup
   largada. O próprio patch guarda os bytes originais para a desinstalação.

### Instalação manual (offline)

Baixe este repositório (**Code → Download ZIP**), extraia e rode o instalador daquela pasta:

```bash
./install.sh                                           # Linux
```

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1  # Windows
```

O formato do patch é texto simples mais bytes crus
([documentado aqui](docs/REVERSE-ENGINEERING.pt-BR.md#formato-do-patch)), então dá para aplicar os das fases até com um
editor hexadecimal.

## Jogando

Não há nada para configurar. Jogue normalmente. Cada Alien aparece quando a história chega no momento dele.

- **O aviso é o som.** Todo Alien novo chega nos dutos com o som de spawn de bastidor do próprio jogo. Daí em
  diante valem as regras de sempre: detector de movimento, barulho, esconderijo.
- **Jeito mais rápido de ver:** *Carregar jogo* → o início da **Missão 10 (A Armadilha)**. Quando Waits e Marlow
  terminam de conversar e você é mandado para o trem, o Alien entra nos dutos da Galleria: escute.
- **Não consegue despistar?** Saia da linha de visão e fique quieto. Depois do tempo dele fora dos dutos ele volta
  para dentro e fica lá por cerca de um minuto. É a sua janela para seguir em frente, então aproveite.
- **Saves.** O mod não mexe nos saves. As mudanças começam no momento da história de cada uma, então um save
  feito no meio de um trecho pode começar aquele trecho sem o Alien novo. O trecho seguinte funciona normalmente.

## Desinstalar

```bash
# Linux
curl -fsSL https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.sh | bash -s -- --uninstall
```

```powershell
# Windows
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/sidnei-almeida/alien-isolation-hyperactivealien/main/install.ps1))) -Uninstall
```

Os arquivos voltam ao original (o de Pesadelo do Bay's Overhaul volta ao do Bay's), byte por byte, conferidos por SHA-256. O **Verificar integridade dos
arquivos** da Steam também remove o mod. Lembre que ele também desfaz todos os outros mods que alteraram
arquivos do jogo.

## Solução de problemas

| Mensagem ou problema | O que fazer |
|---|---|
| *Alien: Isolation was not found in your Steam libraries* | Escolha a pasta no seletor, ou use `--game-dir` / `-GameDir`. |
| *Alien: Isolation is running* | Feche o jogo (no Linux, espere o Proton encerrar) e rode de novo. |
| *this COMMANDS.PAK* (ou *.BML*) *is not the one HyperActive Alien was made for* | Outro mod alterou aquele arquivo, ou os arquivos do jogo são diferentes dos da Steam. Remova o outro mod ou verifique os arquivos do jogo, depois instale de novo. O resto funciona de qualquer jeito. |
| *IRON: not needed without Bay's Overhaul* | Não há nada errado: esse arquivo é só uma correção para o Bay's. |
| Você instalou ou atualizou o Bay's Overhaul depois deste mod | Os arquivos dele substituíram alguns destes. Rode o instalador de novo. |
| *patch failed, original restored* / acesso negado (Windows) | O arquivo não pôde ser gravado. Rode o PowerShell como administrador se o jogo estiver em `Arquivos de Programas`. |
| O Alien nunca aparece | Rode com `--status` / `-Status` e confira se as cinco fases dizem *installed* (o SCI_HUB diz *original*: a Missão 8 não faz mais parte do mod). O trecho começa no momento da história dele, e um save no meio do trecho pode pular ele. |
| O jogo atualizou ou a Steam verificou os arquivos | O mod saiu junto. Rode o instalador de novo. |
| *an older HyperActive Alien version* (status) | Rode o instalador de novo: ele atualiza essas fases no lugar. |
| Windows: *a execução de scripts foi desabilitada* | Isso só afeta rodar um arquivo `.ps1` baixado. Use a linha `irm … \| iex`, ou `powershell -ExecutionPolicy Bypass -File .\install.ps1`. |

## Compatibilidade

- **Bay's Overhaul:** compatível, e a combinação recomendada. O Bay's ajusta os números do Alien; o
  HyperActive muda *onde e quando* ele aparece e acrescenta movimentos no Pesadelo. Os dois dividem quatro arquivos de
  configuração, e as mudanças neles estão listadas [acima](#um-alien-mais-ousado-no-pesadelo).
- **Mods que substituem a árvore de comportamento do Alien** (`BINARY_BEHAVIOR/_DIRECTORY_CONTENTS.BML`, como o Real
  Xeno) conflitam com os movimentos do Pesadelo. O instalador detecta e deixa esse arquivo em paz; o resto instala.
- **Mods que substituem o `COMMANDS.PAK`** de SCI_ANDROIDLAB, SCI_HUB, HAB_SHOPPINGCENTRE, TECH_HUB ou
  HAB_AIRPORT (por exemplo, outros mods de spawn do Alien) conflitam naquela fase. O instalador detecta e pula
  aquela fase.
- **Mods de gráficos, texturas, HUD, legendas, câmera, controle e ASI**
  ([CameraAlien](https://github.com/sidnei-almeida/alien-isolation-cameraalien),
  [VozAlien](https://github.com/sidnei-almeida/alien-isolation-vozalien),
  [QuickTurn](https://www.nexusmods.com/alienisolation/mods/187), ...) não se cruzam com ele.
- **Gerenciadores de mods (Vortex e outros):** esses scripts de fase não fazem parte da maioria dos mods, e os
  arquivos são editados no lugar, então as instalações por hardlink que já existem ficam intactas. Se um
  gerenciador depois instalar uma cópia própria de um desses arquivos, rode o instalador de novo.
- **Dificuldade e DLC:** as mudanças de missão valem em todas as dificuldades, os movimentos novos no Pesadelo. As fases
  de DLC não são alteradas, mas usam os mesmos arquivos de IA, então as mudanças do Alien devem valer lá também (não
  testado).

## Compilando a partir do código

Os patches publicados podem ser refeitos a partir da sua cópia do jogo. Os arquivos do jogo só são lidos.

```bash
git clone https://github.com/sidnei-almeida/alien-isolation-hyperactivealien.git
cd alien-isolation-hyperactivealien
export CATHODELIB_INFO_DAT=/caminho/para/CathodeLib/CathodeLib/Resources/info.dat   # nomes das entidades, veja abaixo
./build.sh                 # refaz patches/ e confere; mostra "patches unchanged" quando bate
tools/selftest.sh          # testa o install.sh de ponta a ponta num jogo falso
pwsh tools/selftest.ps1    # testa o install.ps1 de ponta a ponta num jogo falso
```

O `COMMANDS.PAK` guarda só hashes de 4 bytes, não nomes. Os nomes vêm do `Resources/info.dat` do
[CathodeLib](https://github.com/MattFiler/CathodeLib), e as tabelas lidas ficam em cache em `tools/.cache/`.

| Caminho | O que é |
|---|---|
| `patches/` | O que os instaladores aplicam: `manifest.tsv` (tamanho e SHA-256 de cada arquivo antes e depois), `<FASE>.edits`, `<FASE>.tail`, e `history.tsv` (versões antigas que eles atualizam). O `ai.tsv` e seus `.edits`, `.moves` e `.delta.gz` são os arquivos de IA |
| `tools/hyperactive.py` | O plano: qual Alien vai onde, quais eventos da história fazem ele espreitar, caçar e ir embora, e o fôlego de cada um |
| `tools/m09.py` | Missão 5: a configuração do Alien depois do Kuhlman |
| `tools/m11.py` | Os cinco redirecionamentos de link da Missão 7 |
| `tools/behaviour.py`, `tools/aifiles.py` | Os movimentos do Pesadelo, e todas as mudanças de IA com os patches delas |
| `tools/bmlfile.py` | Leitor e gravador de BML (XML binário) |
| `tools/pakedit.py` | Adiciona entidades, parâmetros e links a um composite acrescentando tabelas |
| `tools/pak2.py`, `tools/sg.py` | Leitor de `COMMANDS.PAK`, hash ShortGuid |
| `tools/validate.py` | Verificações estruturais num arquivo alterado |
| `tools/build.py`, `tools/make_patches.py`, `tools/check_patches.py` | Pipeline de build e verificação do formato do patch |
| `tools/escape.py` | Compara cada trecho com as áreas do Alien no jogo original: distância até armários e dutos, espaço na navmesh |
| `tools/world.py`, `tools/navmesh.py` | Posição no mundo de cada entidade (transformações compostas pela árvore de composites), e a navmesh Detour da fase |
| `tools/graph.py`, `dumpcomp.py`, `inlinks.py`, `alienscan.py`, `ambgate.py` | Ferramentas de pesquisa: despejar um composite, listar links, achar Aliens e gates ambientes |
| `tools/selftest.sh`, `tools/selftest.ps1`, `tools/make_fixture.py` | Testes dos instaladores com dados sintéticos, rodados pelo CI no Linux e no Windows |

## Créditos

- **Matt Filer**: [CathodeLib](https://github.com/MattFiler/CathodeLib) e
  [OpenCAGE](https://github.com/MattFiler/OpenCAGE) (MIT). Anos de engenharia reversa da engine Cathode tornaram
  o `COMMANDS.PAK` legível. O HyperActive Alien tem seu próprio leitor e gravador, e usa as tabelas de nomes do
  CathodeLib na hora de refazer os patches.
- [**Bay's Alien Isolation Overhaul**](https://www.nexusmods.com/alienisolation/mods/16): o ajuste de Alien em
  cima do qual este mod foi feito.
- [**Prepare to die all time**](https://www.nexusmods.com/alienisolation/mods/30): a ideia que começou tudo, de
  que o Alien deveria aparecer onde o jogo te deixa relaxar.
- **Real Xeno**, de Elusive62: as ideias da descida, da armadilha, do flanco e da aproximação lenta. Aqui é uma
  implementação separada, sem nenhum arquivo dele.
- Mods irmãos: [CameraAlien](https://github.com/sidnei-almeida/alien-isolation-cameraalien) (câmera no controle)
  e [VozAlien](https://github.com/sidnei-almeida/alien-isolation-vozalien) (o Alien ouve o seu microfone).

## Aviso legal

O HyperActive Alien é uma modificação não oficial feita por fã. Não é afiliado nem endossado pela SEGA, Creative
Assembly ou 20th Century Studios. Alien: Isolation e todas as marcas relacionadas pertencem aos seus donos.
Nenhum arquivo do jogo é distribuído: os patches são 65 KB de edições em scripts de fase e arquivos de IA, aplicadas na
sua própria cópia.

## Licença

[MIT](LICENSE) © 2026 Sidnei Alves de Almeida
