# Notas de engenharia reversa

[🇺🇸 Read in English](REVERSE-ENGINEERING.md)

Como o HyperActive Alien altera os scripts de fase de Alien: Isolation, e o que precisou ser descoberto para fazer
isso com segurança. Tudo aqui foi conferido na versão final da Steam. Offsets estão em bytes e valores em
little-endian, salvo indicação. Os nomes vêm do `info.dat` do [CathodeLib](https://github.com/MattFiler/CathodeLib).
O arquivo em si só guarda hashes.

- [Onde fica a lógica das fases](#onde-fica-a-lógica-das-fases)
- [ShortGuid](#shortguid)
- [Estrutura do COMMANDS.PAK](#estrutura-do-commandspak)
- [Regras de ordem que o jogo exige](#regras-de-ordem-que-o-jogo-exige)
- [O arquétipo do Alien de bastidor](#o-arquétipo-do-alien-de-bastidor)
- [Aliens ambientes e por que alguns trechos não têm nenhum](#aliens-ambientes-e-por-que-alguns-trechos-não-têm-nenhum)
- [Adicionar uma entidade sem reescrever o arquivo inteiro](#adicionar-uma-entidade-sem-reescrever-o-arquivo-inteiro)
- [Missão 5: uma configuração depois do Kuhlman](#missão-5-uma-configuração-depois-do-kuhlman)
- [Missão 7: cinco links redirecionados](#missão-7-cinco-links-redirecionados)
- [Os Aliens novos](#os-aliens-novos)
- [O som do Alien](#o-som-do-alien)
- [O fôlego](#o-fôlego)
- [A árvore de comportamento](#a-árvore-de-comportamento)
- [Formato do patch](#formato-do-patch)
- [Nomes internos das missões](#nomes-internos-das-missões)

## Onde fica a lógica das fases

Cada fase tem um `DATA/ENV/PRODUCTION/<FASE>/WORLD/COMMANDS.PAK`, escrito pelo Cathode, a engine do jogo. Ele
guarda um grafo de **composites**: missões da história como
`SCRIPT_STORYMISSION\M12_TASK_FOR_WAIT\M12_PART_01\M12_PT01`, scripts ambientes, e **arquétipos** reutilizáveis
como `ARCHETYPES\GAMEPLAY\BACKSTAGEPLAYERDETECTION`. Um composite contém entidades:

- **entidades de função**, instâncias de um tipo de nó embutido (`LogicGate`, `TriggerSimple`, `XENOMORPH_NPC`, …)
  ou de outro composite;
- **variáveis**, as entradas e saídas do composite;
- **proxies** e **aliases**, referências para dentro de outros composites.

As entidades têm **parâmetros** (valores tipados) e **links**: "quando a entidade A disparar o pino X, chame o pino
Y da entidade B". Quase toda a lógica de missão do jogo é esse grafo.

## ShortGuid

Todo id do arquivo (ids de entidade, nomes de pino, nomes de parâmetro, nomes de tipo) é um ShortGuid de 4 bytes
de uma string:

```python
def short_guid(name: str) -> bytes:
    h = sha1(name.encode()).digest()
    words = b''.join(h[i:i+4][::-1] for i in range(0, 16, 4))   # 4 primeiras palavras, cada uma com bytes invertidos
    return sha1(words.hex().upper().encode()).digest()[:4]      # ordem de bytes do arquivo
```

Nossas ferramentas mostram os ids como o u32 little-endian em hexa, com `#` na frente. Por exemplo, `#4f5d31b8` é
`CancelWithdraw`. Ids de entidade não são hashes dos nomes delas. São arbitrários, então os nomes precisam vir da
tabela do CathodeLib.

## Estrutura do COMMANDS.PAK

```
0x00  3 × guid          pontos de entrada
0x0C  u32 ×4            offset/4 da tabela de parâmetros, nº de parâmetros, offset/4 da tabela de composites, nº de composites
...   dados dos composites (tabelas de todos os composites, sem ordem definida)
...   tabela de parâmetros (offsets de todos os valores tipados)
fim   tabela de composites (offset/4 de cada registro de composite)
```

Todos os offsets são offsets do arquivo divididos por 4, e tudo é alinhado a 4 bytes. Um **registro de composite**
que começa no offset `rec` do arquivo:

| Offset | Conteúdo |
|---|---|
| `rec+0` | u32 0 |
| `rec+4` | 24 bits baixos: offset/4 do cabeçalho do composite. O nome, terminado em NUL, começa 4 bytes depois do início do cabeçalho |
| `rec+8` | par 0 (cabeçalho) |
| `rec+16` | guid do composite |
| `rec+20 + 8·(k−1)` | par *k* = (offset/4, contagem) para k = 1…11: CONNECTIONS, PARAMETERS, ALIASES, ALIAS_HASH, VARIABLES, PROXIES, FUNCTIONS, RESOURCES, CAGEANIM, TRIGSEQ, UNUSED |
| `rec+108` | (primeiro, último+1): faixa das instâncias de composite dentro de FUNCTIONS |

Entradas das tabelas:

| Tabela | Entrada | Aponta para |
|---|---|---|
| CONNECTIONS | 12 bytes: entidade, offset/4, contagem | registros de link de 16 bytes: id do link, pino de origem, pino de destino, entidade de destino |
| PARAMETERS | 12 bytes: entidade, offset/4, contagem | refs de 8 bytes: nome do parâmetro, offset/4 do valor |
| FUNCTIONS | 8 bytes: entidade, guid do tipo de nó ou do composite | |
| VARIABLES | 12 bytes: entidade, tipo, nome | o nome é o pino que os links de/para uma instância do composite usam |
| PROXIES | 20 bytes | |

Um valor é um guid de tipo seguido dos dados. Por exemplo, um bool é `f00b7696` seguido de um u32.

Um comportamento que vale conhecer: um parâmetro com o nome de um dos **métodos** da entidade e valor float (por
exemplo `activate = 2.0` ou `trigger = 0.01`) faz o jogo chamar esse método sozinho, tantos segundos depois de
carregar a fase. Zero significa nenhuma chamada. Os scripts originais usam muito isso para preparar a fase.

## Regras de ordem que o jogo exige

Conferidas nos arquivos que alteramos:

- As entradas de CONNECTIONS e PARAMETERS ficam **ordenadas pelo id da entidade** (como u32) e sem repetição.
- As refs de um parâmetro ficam **ordenadas pelo id do nome** (como u32).
- FUNCTIONS não é ordenada, mas **as instâncias de outros composites ficam contíguas**. A faixa de índices delas,
  `[primeiro, último+1)`, fica em `rec+108`. Composites de uma entidade só mostram `(0, 0)`.

O `tools/validate.py` confere tudo isso em cada composite alterado, e também que "nenhum link aponta para uma
entidade que não existe".

## O arquétipo do Alien de bastidor

`ARCHETYPES\GAMEPLAY\BACKSTAGEPLAYERDETECTION` é o módulo que o jogo usa para um Alien que vive nos dutos.

Entradas:

| Pino | Id | O que faz |
|---|---|---|
| `activate` | | cria o Alien (uma vez, até ele sumir) |
| `deactivate` | | faz ele sumir na hora |
| `withdraw_despawn` | `#0a482273` | recuo permanente por 45 s, depois some |
| `withdraw_hide` | | recuo permanente que deixa uma busca em andamento terminar (forçado depois de 45 s); nos dutos, ele fica lá, fora do detector de movimento |
| `force_withdraw_hide` | `#dd94d07f` | o mesmo, forçado na hora |
| `unhide` | | encerra o esconderijo: volta ao comportamento normal de bastidor, com a config HOLD ou ALERT conforme `use_backstage_hold` |
| `CancelWithdraw` | `#4f5d31b8` | config MODERATE: sai dos dutos e caça |
| `RestoreWithdraw` | `#b41b7956` | volta ao comportamento de recuo |
| `SetBackstageAlert` | `#ea4dceb8` | aplica a config BACKSTAGEALERT |

Parâmetros:

| Parâmetro | Id | Padrão |
|---|---|---|
| `use_backstage_hold` | `#a4be3e76` | false |
| `use_tactical_pos` | `#b734b368` | false |
| `Force_Spawn_Sound` | `#180c9f8e` | false; quando true, toca `Play_ALIEN_BackstageSpawn` no spawn |
| `spawn_positions` | `#09fe4a55` | |

Saídas: `activated` (no `finished_spawning`), `deactivated`, `entered_backstage`, `exited_backstage` e os eventos
de varredura. `entered_backstage` e `exited_backstage` vêm de um `NPC_navmesh_type_monitor` que observa se o Alien
está na navmesh dos dutos. O `CancelWithdraw` desliga esse monitor (então o par fica mudo enquanto ele caça); a
família `withdraw_hide` liga de novo.

Dentro dele, o `BackstageAlien` (um `XENOMORPH_NPC`) tem `force_backstage_on_respawn = true` e posição 0. Por
isso o Alien nasce **nos dutos, na posição da instância do arquétipo**. Depois do spawn, um `LogicGate` em
`use_backstage_hold` aplica uma de duas configs de IA:

- **BACKSTAGEHOLD**: `role_timeout = -1`. Nunca sai dos dutos sozinho.
- **BACKSTAGEALERT**: `role_timeout` de 200–400 s (60–120 s com o mod). Se nada atrair o Alien antes, ele desce sozinho depois desse
  tempo. O valor é o mesmo no original e no Bay's Overhaul.

O HyperActive Alien deixa `use_backstage_hold` no padrão (false), então os Aliens dele usam BACKSTAGEALERT.

## Aliens ambientes e por que alguns trechos não têm nenhum

O Alien "ambiente", que ronda a fase, fica em `SCRIPT_AMBIENTMISSION\<FASE>\AMBIENTMISSION_01\AMB_01_SCRIPT`. Ele
só roda quando **nenhuma missão da história está ativa naquela fase** (um `MissionSelect` mais um reset de
`LogicAll`). Também depende do número interno da missão: normalmente fica ativo quando `MissionNumber ≥ 9.1` e
(`< 15.1` ou `≥ 26.1`). A HAB_AIRPORT usa `< 12.1`, e a TECH_HUB usa `≤ 15.1`.

Então, enquanto uma missão da história roda numa fase, o Alien ambiente dela fica desligado. Se a missão não
trouxer um Alien próprio, nada caça você. É essa lacuna que o HyperActive Alien preenche. Ele reaproveita a
**posição** do ponto de spawn do script ambiente, um lugar que os level designers já prepararam para um Alien de
bastidor.

## Adicionar uma entidade sem reescrever o arquivo inteiro

Reescrever o `COMMANDS.PAK` inteiro mexeria em milhões de bytes. O HyperActive Alien altera um composite por vez
e **acrescenta** no fim do arquivo (`tools/pakedit.py`):

1. Copia a tabela FUNCTIONS do composite, insere a instância nova no índice `último+1` da faixa de instâncias de
   composite, e grava `(primeiro, último+2)` em `rec+108`.
2. Monta uma tabela PARAMETERS nova: as entradas antigas mais as refs da entidade nova (ordenadas por nome), com
   todas as entradas ordenadas pelo id da entidade.
3. Para cada entidade que ganha um link novo, grava um array novo com os links antigos dela mais os novos. Depois
   monta uma tabela CONNECTIONS nova que aponta as outras entidades para os arrays antigos delas, ordenada pelo id
   da entidade.
4. Acrescenta tudo isso no fim do arquivo e redireciona os pares 1, 2 e 7 do registro do composite.

As tabelas antigas ficam onde estavam, sem referência. Nada mais se move no arquivo, então todos os outros
offsets continuam válidos. Os ids novos de entidades e links são determinísticos
(`sha1("hyperactive-alien/<FASE>/<n>")[:4]`), e os ids novos de entidade são conferidos contra colisão com todos
os ids do arquivo. Rodar o build duas vezes dá os mesmos bytes.

Cada Alien novo é uma instância de `BACKSTAGEPLAYERDETECTION` com dois parâmetros: `position` (compartilhada com
o ponto de spawn do script ambiente) e `Force_Spawn_Sound = true` (compartilhado com um bool true que já existe).
Ele também recebe links de entidades da história que já existem para os pinos `activate`, `CancelWithdraw` e
`withdraw_despawn`.

## Missão 5: uma configuração depois do Kuhlman

O hospital (`SCI_HOSPITALUPPER`, `M09_GET_INTO_HOSPITAL\M09_PART_02\M09_PT02`) usa um `Xenomorph_NPC_1` comum,
não o arquétipo de bastidor. O `NPC_AlienConfig_1` dá `MILD` a ele ao nascer, e o `NPC_AlienConfig_3`/`_4` dão
`MILD` de novo depois de um checkpoint. Com o ajuste recomendado, o `MILD` deixa ele nos dutos por 17–60 s
(`Vent_Attract_Time`) e a 8–29 m de você e 12–29 m do objetivo. Depois do Kuhlman o objetivo é o elevador, então
ele quase não voltava. `MODERATE` (modelo `DEFAULT`): 9–40 s, 0–21 m e 8–21 m.

`Dr_Kuhlman_death_scene.kill_kuhlman` → `TriggerBindCharacter_8` (preso ao Alien) → `Logic_Vent_Entrance_1.exit`
leva ele para o duto com o Kuhlman. O `tools/m09.py` adiciona um `NPC_AlienConfig` e o `VariableString` dele
(`MODERATE`, um valor de texto que o arquivo já tem) e mais uma saída desse bind. A missão termina no elevador
(`Logic_LiftUseLeavingNow` → `MissionComplete`, conquista `Mission5`).

## Missão 7: cinco links redirecionados

Em `SCRIPT_STORYMISSION\M11_SAVING_KANE\M11_PART_01\M11_PT01` (SCI_ANDROIDLAB), o `BackstagePlayerDetection_1`
que a missão já tinha ficava quase sempre contido. Cinco registros de link são alterados no lugar (mesmo
tamanho, 24 bytes no total):

| # | Link (origem → destino) | Era | Agora | Efeito |
|---|---|---|---|---|
| E1 | `CMD_GoTo_1.succeeded` → `BackstagePlayerDetection_1` | `RestoreWithdraw` | `CancelWithdraw` | depois da cena do rapto ele caça em vez de voltar para os dutos (até o fôlego mandar ele de volta) |
| E2 | `HAM_PLAYER.on_changed` → … | `HUMANS_UNAVAILABLE.set_true` | `Alerted.set_true` | sobreviventes ficando hostis não cancelam mais a cena. `Alerted` já tinha exatamente esse link, então o novo é uma duplicata inofensiva |
| E3 | `Hacking_Standalone_1` → `BackstagePlayerDetection_1` | `withdraw_despawn` | `SetBackstageAlert` | o hack não manda mais ele embora; ele entra no timer de alerta |
| E4 | `VariableBool_scene_started.on_disallowed` → … | `HUMANS_UNAVAILABLE.set_true` | `BackstagePlayerDetection_1.CancelWithdraw` | se os sobreviventes já estiverem mortos, ele sai caçando |
| E5 | `HAM_ALIEN.on_changed` → … | `HUMANS_UNAVAILABLE.set_true` | `Alerted.set_true` | os sobreviventes sentirem o Alien primeiro também não cancela mais a cena. Ele te segue pelos dutos, e no teste no jogo (beta da 0.2.0) passou rastejando bem em cima deles antes de você chegar na porta. `Alerted` também já tinha esse link |

A cena precisa, nesta ordem: os sobreviventes nascidos (`PlayerTriggerBox_37` → `SPAWN_HUMANS`); você cruzar uma
das duas portas (`PlayerTriggerBox_Trigger_Scene_alien`, `PlayerTriggerBox_31`, um `LogicOnce`); o Alien nascido
(`TriggerBindCharacter_62` prende ele); `HUMANS_UNAVAILABLE` ainda falso; aí o `ZONE_ALIEN_SCENE` carrega e o
`Grunt_NPC_Pistol_2` guarda a arma (`CMD_HolsterWeapon_1.success` → `Scene_1.start`). Um sobrevivente morto antes
disso ainda cancela a cena de vez (`LogicCounter_2` → `VariableBool_scene_started`), e aí o E4 manda o Alien sair.

### Os guardas que congelam na sacada (E6)

Bug do jogo original, relatado desde 2014. Nas prateleiras do depósito (`Scene_3`), o Alien leva um dos três
sobreviventes (`Grunt_NPC_Pistol_civ1`) e os outros dois (`cv4`, `cv5`) às vezes ficam congelados de vez. A cena dura
19,400 s, mas a chave `end` fica em 19,367 s, e `end` → `Zone_4.request_unload` descarrega a zona que contém a
própria cena. A causa provável: quando a zona some antes de esses últimos 33 ms tocarem (um quadro a 30 fps, dois a
60, três a 100), os dois nunca são soltos do `CMD_PlayAnimation` (`override_all_ai`).

O `tools/m11.py` dispara o mesmo link a partir de `Scene_3.animation_finished` (4 bytes, mesmo tamanho). O original
já usa essa saída, para `CollisionBarrier_1.disable`. As ordens que acordam os dois continuam vindo depois do
descarregamento (`Zone_4.on_unloaded` → `LogicOnce_15`). Confirmado em jogo.

## Os Aliens novos

| Fase | Composite da história | Posição de spawn vem de | Espreitar (`activate`) | Caçar (`activate` + `CancelWithdraw`) | Ir embora (`withdraw_despawn`) |
|---|---|---|---|---|---|
| HAB_SHOPPINGCENTRE | `M14_MARLOW_INVESTIGATION\M14_PART_01\M14_PT01` | `BackstagePlayerDetection` do ambiente | `GetToTransit.on_delay_finished` | | |
| TECH_HUB | `M29_PLAN_B\M29_PART_04\M29_PT_04` | `POSM_SpawnPos1` do ambiente | `Door_MED_3.started_opening`, `PreStartMissionSetup_1.LevelLoaded` | | |
| HAB_AIRPORT | `M32_RACE_TO_FREE_THE_TORRENS\M32_PART_03\M32_PT03` | `AlienSpawnPos1` do ambiente | `PlayerTriggerBox_6.on_entered` | | |

Onde não há link de "ir embora", a troca de fase encerra o Alien junto com todo o resto da fase. O
`tools/hyperactive.py` é esta tabela em código. A versão 0.1.0 também caçava em `PlayerTriggerBox_1.on_entered` na
Missão 10 (ao chegar à plataforma do trem). É um beco sem saída que você não pode deixar até o trem chegar, então
a caçada saiu.

A Missão 8 (`SCI_HUB` `M12_PT01`, e `HAB_SHOPPINGCENTRE` `M12_PT03` na Galleria) teve Aliens novos até os
últimos builds beta da 0.2.0 e saiu depois do teste no jogo. O que se aprendeu ali:

- A Taylor fica ferida na plataforma da estação desde o início da missão (com uma cutscene pré-renderizada ali)
  até `ConsoleUsed2ndTime_ActivateTransit`, cujo `LogicDelay_TrainIsON.triggered` tira ela e o Samuels do jogo.
- Os quatro bandidos nascem em `Trigger_ReturnToStation` e esperam fora de vista (`CMD_Idle`) até você chamar o
  trem. Um Alien caçando achou e matou todos antes de o jogador encontrar eles. Esconder ele nesse meio-tempo com
  `force_withdraw_hide` quebrou a conversa deles do mesmo jeito, e o caminho de esconder do arquétipo
  (`LogicGate_2.on_disallowed` → `ShowInTracker_Hide.set_false`) tira o Alien do detector de movimento até o
  `unhide`.
- O Alien nunca descia em lugar nenhum além da estação do trem, e ficou mudo mesmo com o banco de som pedido (veja
  a próxima seção).

Daí a regra no `tools/hyperactive.py`: nunca onde há personagens da história por perto ou conversando. O
`SCI_HUB` continua no manifesto como fase aposentada (veja [Formato do patch](#formato-do-patch)).

Nascer executa o recuo de bastidor do arquétipo no `finished_spawning`, o que desfaria um `CancelWithdraw`
mandado no mesmo instante. Por isso, onde um Alien só nasce para caçar, a própria saída `activated` dele também
manda o `CancelWithdraw`. Nenhum trecho atual faz isso, mas a regra fica no código.

## O som do Alien

Os sons do Alien ficam no banco Wwise `Alien`. Toda fase lista esse banco em `WORLD/SOUNDLOADZONES.DAT`, mas nada
carrega ele até um script pedir. As missões feitas com Alien fazem isso com um `SoundLoadBank`. O `M14_PT02` do
TECH_HUB tem um com `sound_bank` = "Alien" e `trigger_via_pin` = true, disparado por `StartMission` →
`load_bank`, mais um link de `sound_bank` para um `VariableString.reference` com o mesmo nome. O `M11_PT01` coloca
"Alien" na lista do banco da missão. As histórias onde o mod coloca Aliens não carregam esse banco, então até os
primeiros builds da 0.2.0 esses Aliens ficavam mudos (percebido no teste, Missão 8).

Todo composite de história que não carrega "Alien" agora ganha esse mesmo par: o `SoundLoadBank` e o
`VariableString` dele. Ele é disparado pelos eventos que carregam os bancos da própria missão, e de novo pelos
eventos que chamam o Alien, porque um save feito antes de instalar o mod já tem os bancos da missão carregados e
nunca pede de novo. Os dois valores de parâmetro já existem em cada arquivo: a
string "Alien" (o `VariableString` dos scripts ambientes usa ela) e o `true` do arquétipo.

| Composite da história | Carregava "Alien" antes | Agora carrega em |
|---|---|---|
| `M11_PT01` (Missão 7) | sim, `SoundLoadBank_3` no `MissionStart` | sem mudança |
| `M14_PT01` (Missão 10) | não | `SetPlayerInventory.on_allowed`, `GetToTransit.on_delay_finished` |
| `M29_PT_04` (Missão 15) | não (não carrega banco nenhum) | `PreStartMissionSetup_1.LevelLoaded`, `Door_MED_3.started_opening` |
| `M32_PT03` (Missão 17) | não | `StartMission.StartMission`, `PlayerTriggerBox_6.on_entered` |

A Missão 8 ficou muda mesmo com o banco pedido, e não é por falta de memória de som: os bancos dela mais o
`Alien` dão 8,6 MB, e missões originais carregam o mesmo tanto (o hospital, `M09_PT02`: 8,7 MB; a Missão 7:
8,4 MB). Os trechos que o mod mantém carregam menos: Missão 10 4,8 MB, Missão 15 4,3 MB, Missão 17 6,9 MB.

O banco tem só a criatura: voz, respiração, passos, dutos, ataques (550 sons, 52 eventos, nenhum objeto de
música). A trilha fica nos bancos de conjunto de música `MS_1`…`MS_10`, tocados por um `MusicController` na
missão: as Missões 10 e 17 têm os dois (`MS_4`, `MS_9`), o trecho do Tech Hub da Missão 15 não tem nenhum e fica
sem trilha.

## O fôlego

Os trechos acima nunca foram feitos para ter Alien. Muitos têm poucos armários para se esconder, ou nenhum. O
`tools/escape.py` mede isso contra as áreas do Alien no próprio jogo (mediana a partir de pontos ao longo do
trecho, armários no mesmo andar):

| Trecho | Armário mais perto | Duto do jogador mais perto | Nenhum dos dois a 15 m |
|---|---|---|---|
| Missão 5, hospital (jogo) | 8,1 m | 10,1 m | 12% |
| Missão 4, Comms (jogo) | 11,2 m | 14,1 m | 8% |
| Missão 7, Sintéticos Seegson | nenhum | 10,5 m | 32% |
| Missão 8, trânsito de San Cristobal (saiu) | 9,9 m | 28,4 m | 23% |
| Missões 8 / 10, Galleria | nenhum | 14–17 m | 41–60% |
| Missão 15, saguão da Lorenz SysTech | 35 m | 11,2 m | 33% |
| Missão 17, terminal Spaceflight | nenhum | 20,0 m | 65% |

O espaço em si não é mais apertado: a área andável da navmesh até 12 m de caminhada é parecida nos dois grupos
(quase sempre 70–90 m²). O que falta é onde quebrar o contato. Com um Alien que continua vasculhando uma área
pequena, é assim que fica impossível despistar. Por isso todo Alien em que o mod mexe, inclusive o da Missão 7,
ganha dois timers `TriggerDelay` do próprio jogo (parâmetro `Sec`, um float; os valores são reaproveitados da tabela
de parâmetros, que já tem todos eles):

| Link | Por quê |
|---|---|
| Alien `.exited_backstage` → OUT `.trigger` | o relógio começa quando ele sai dos dutos |
| Alien `.entered_backstage` → OUT `.abort` | ele voltou sozinho: nada a fazer |
| evento da história que começa uma caçada → OUT `.trigger` | o `CancelWithdraw` desliga o monitor por trás do `exited_backstage`, então a própria caçada dispara o relógio |
| OUT `.delayed_trigger` → Alien `.withdraw_hide`, REST `.trigger` | de volta aos dutos: a busca em andamento pode terminar, forçado depois de 45 s |
| REST `.delayed_trigger` → Alien `.unhide` | volta a espreitar, com a config normal dele |
| Alien `.deactivated` → OUT, REST `.abort` | ele sumiu |
| evento da história em `withdraw_despawn`, `deactivate`, `*_hide`, `force_withdraw_despawn` → OUT, REST `.abort` | a história tirou ele: nunca trazer de volta |
| evento da história em `CancelWithdraw`, `RestoreWithdraw`, `unhide` → REST `.abort` | a história trouxe ele para fora: não desfazer |

OUT e REST são 60 s cada em todo lugar (o trânsito de San Cristobal da Missão 8 tinha 90 s / 40 s, com armários
por perto).

O REST fica dentro dos tempos de duto rápidos com que o mod foi feito (`Vent_Attract_Time_Max` de 30 a 60 s no
ALIENCONFIGS, onde o Bay's Overhaul vem com 90–200 s), então o fôlego nunca vira uma pausa longa.

O Alien da Missão 7 tem `use_backstage_hold = true`, então o `unhide` devolveria ele ao HOLD (fica nos dutos a menos
que você faça barulho). Mais um atraso, 1 s depois do descanso, chama `SetBackstageAlert` para ele continuar
descendo sozinho, como o hack (E3) deixou.

Recuar, esconder e `unhide` são o mecanismo do próprio jogo: o script original da Missão 10 em TECH_HUB
(`M14_PT02`) controla o Alien dele com as mesmas entradas `force_withdraw_hide`, `unhide`, `CancelWithdraw` e
`RestoreWithdraw`.

As entidades de função entram antes das instâncias de composite em FUNCTIONS, que de qualquer forma não é ordenada
por id (em SCI_HUB, só 72 dos 1365 composites com mais de duas a têm ordenada). O `tools/validate.py` rejeita link
para entidade que não existe, a menos que o arquivo original já tenha exatamente aquele link: o `M11_PT01` já vem
com um (`#9a1b7eb6`, um gatilho que nunca é definido mas tem links para 19 atrasos).

## A árvore de comportamento

O comportamento de todos os personagens fica num arquivo só, `DATA/BINARY_BEHAVIOR/_DIRECTORY_CONTENTS.BML`: XML binário
com uma tabela de nós e um bloco de textos, em que cada nó aponta para seus textos e seu primeiro filho por offset (o
`tools/bmlfile.py` traz o layout, e regrava o original byte por byte). O `tools/behaviour.py` acrescenta estes galhos,
cada um atrás de um `ConditionGameIsDifficulty` para `IRON:3` (Pesadelo):

| Galho | Onde | O quê |
|---|---|---|
| `CHECK` | `alien_behave`, antes da resposta de suspeita | o chiado, depois uma caminhada lenta até a última posição percebida |
| `TRAP_RELEASE` | `alien_behave`, antes do galho de killtrap | encerra a armadilha quando a estadia nos dutos acaba; o jogo espera enquanto houver uma |
| `DROP`, `TRAP` | `alien_backstage_stalk`, ao lado da ronda | descer para olhar; rondar com killtraps liberadas (no jogo isso fica atrás de uma opção de debug) |
| `FLANK` | `alien_attack_core`, `alien_threat_aware`, depois do sorteio de 20% do jogo | um segundo sorteio de 50%: 60% no total |

O `check_nodes` só aceita nós iguais a algum que a árvore já tem (mesma classe, mesmos atributos, valores conhecidos),
fora a checagem de dificuldade. `DROP` e `TRAP` esperam o `killtrap_time` da configuração, então as configs HOLD, em que
um script segura o Alien nos dutos, recebem `killtrap_time = -1` (nunca).

Em `ALIENCONFIGS`, os valores `near_*_exclusion_radius` são da busca no chão (`AreaSweep`). A distância nos dutos é o
`min_distance` e o `max_distance` do `BackstageAreaSweep`.

## Formato do patch

O `patches/manifest.tsv` tem uma linha por fase, separada por tabs: fase, tamanho original, SHA-256 original,
tamanho com patch, SHA-256 com patch.

O `patches/<FASE>.edits` lista as mudanças no lugar, uma por linha: offset decimal, bytes originais (hexa), bytes
novos (hexa). Linhas começando com `#` são comentários. Uma linha pode manter alguns bytes como estão (original =
novo): são bytes que uma versão antiga editou e esta não. Gravá-los de volta é o que restaura uma instalação
antiga.

O `patches/<FASE>.tail` guarda os bytes crus acrescentados depois do fim original do arquivo. Não existe se nada
for acrescentado.

- **Instalar:** conferir que o SHA-256 do arquivo é o original, gravar cada trecho *novo*, acrescentar o tail e
  conferir o SHA-256 com patch.
- **Desinstalar:** conferir o SHA-256 com patch, truncar no tamanho original, gravar cada trecho *original* e
  conferir o SHA-256 original.
- **Atualizar:** o `patches/history.tsv` lista versões antigas de cada arquivo (fase, tamanho, SHA-256). Se o
  arquivo bater com uma delas, desinstalar como acima (o resultado tem que dar o SHA-256 original) e instalar.

- **Fase aposentada:** uma fase que esta versão deixa original mantém uma linha no manifesto com patched =
  original, e um `.edits` só com linhas de manter. Sobre uma versão antiga os instaladores desinstalam como acima,
  e avisam que a fase não faz mais parte do mod.

O `patches/ai.tsv` lista os arquivos de IA: nome, caminho, a que o patch se aplica (`game`, ou `bays` para um arquivo do
Bay's Overhaul), tamanho e SHA-256 originais, tamanho e SHA-256 com o patch. Arquivos que não mudam de tamanho têm um
`.edits` como acima. A árvore de comportamento tem um `.moves` (offset novo, offset original, tamanho: para onde foi cada
trecho de bytes originais) e um `.delta.gz`: um byte para cada byte do arquivo novo, que é ou o que somar (mod 256) ao
byte original que foi parar ali, ou o próprio byte novo. Todo byte original vai para algum lugar, então subtrair devolve
o original.

O `tools/make_patches.py --keep PATCHES_ANTIGOS` leva as duas coisas adiante: os arquivos antigos vão para o
`history.tsv`, e todo byte que o `.edits` antigo tocava continua coberto. O `tools/check_patches.py` valida o
formato: tamanhos, faixas, sobreposições, o histórico e arquivos órfãos.

## Nomes internos das missões

Os nomes dos composites dão a lista interna de missões. São 21 missões internas para as 19 do jogo, porque duas
missões do jogo ocupam duas internas cada (nomes como aparecem no jogo em português):

| Jogo | Interna |
|---|---|
| 1 Fechando o Livro | M01_INTRO_TORRENS |
| 2 Bem-vinda a Sevastopol | M04_WELCOME_TO_THE_SEVASTOPOL |
| 3 Encontros | M06_TRAVEL_TO_COMMS |
| 4 Seegson Comunicações | M07_INSIDE_COMMS |
| 5 A Quarentena | M09_GET_INTO_HOSPITAL |
| 6 O Surto | M10_HOSPITAL_PLAYABLE |
| 7 Sintéticos Seegson | M11_SAVING_KANE |
| 8 Refúgio | M12_TASK_FOR_WAIT |
| 9 Sinal | M13_LV426 |
| 10 A Armadilha | M14_MARLOW_INVESTIGATION |
| 11 Contenção de Risco | M15_JUST_A_NAME |
| 12 A Solução Sintética | M16_RETURN_TO_MHQ |
| 13 Consulta | M21_GET_ACROSS_TO_MUTHER, M22_ALL_FATHER_CORE |
| 14 A Descida | M25_ROCK_BOTTOM |
| 15 A Mensagem | M27_ANESIDORA, M29_PLAN_B |
| 16 Transmissão | M30_CALLING_ALL_TORRENS |
| 17 Desolação | M32_RACE_TO_FREE_THE_TORRENS |
| 18 Um Futuro de Todos | M33_SHOWDOWN |
| 19 Isolamento | M34_EPILOGUE |
