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
- [Missão 7: quatro links redirecionados](#missão-7-quatro-links-redirecionados)
- [Os Aliens novos](#os-aliens-novos)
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
| VARIABLES | 12 bytes | |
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
| `force_withdraw_hide` | `#dd94d07f` | força ele para os bastidores e esconde |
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
de varredura.

Dentro dele, o `BackstageAlien` (um `XENOMORPH_NPC`) tem `force_backstage_on_respawn = true` e posição 0. Por
isso o Alien nasce **nos dutos, na posição da instância do arquétipo**. Depois do spawn, um `LogicGate` em
`use_backstage_hold` aplica uma de duas configs de IA:

- **BACKSTAGEHOLD**: `role_timeout = -1`. Nunca sai dos dutos sozinho.
- **BACKSTAGEALERT**: `role_timeout` de 200–400 s. Se nada atrair o Alien antes, ele desce sozinho depois desse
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

## Missão 7: quatro links redirecionados

Em `SCRIPT_STORYMISSION\M11_SAVING_KANE\M11_PART_01\M11_PT01` (SCI_ANDROIDLAB), o `BackstagePlayerDetection_1`
que a missão já tinha ficava quase sempre contido. Quatro registros de link são alterados no lugar (mesmo
tamanho, 20 bytes no total):

| # | Link (origem → destino) | Era | Agora | Efeito |
|---|---|---|---|---|
| E1 | `CMD_GoTo_1.succeeded` → `BackstagePlayerDetection_1` | `RestoreWithdraw` | `CancelWithdraw` | depois da cena do rapto ele continua caçando em vez de voltar para os dutos |
| E2 | `HAM_PLAYER.on_changed` → … | `HUMANS_UNAVAILABLE.set_true` | `Alerted.set_true` | sobreviventes ficando hostis não cancelam mais a cena. `Alerted` já tinha exatamente esse link, então o novo é uma duplicata inofensiva |
| E3 | `Hacking_Standalone_1` → `BackstagePlayerDetection_1` | `withdraw_despawn` | `SetBackstageAlert` | o hack não manda mais ele embora; ele entra no timer de alerta |
| E4 | `VariableBool_scene_started.on_disallowed` → … | `HUMANS_UNAVAILABLE.set_true` | `BackstagePlayerDetection_1.CancelWithdraw` | se os sobreviventes já estiverem mortos, ele sai caçando |

## Os Aliens novos

| Fase | Composite da história | Posição de spawn vem de | Espreitar (`activate`) | Caçar (`activate` + `CancelWithdraw`) | Ir embora (`withdraw_despawn`) |
|---|---|---|---|---|---|
| SCI_HUB | `M12_TASK_FOR_WAIT\M12_PART_01\M12_PT01` | `AlienSpawnPos1` do ambiente | `TerminalPowered.on_delay_finished` | `ConsoleUsed2ndTime_ActivateTransit.on_delay_finished` | `Trigger_ReturnToStation.on_entered` |
| HAB_SHOPPINGCENTRE | `M12_TASK_FOR_WAIT\M12_PART_03\M12_PT03` | `BackstagePlayerDetection` do ambiente | `Checkpoint_MissionPartStart.finished_saving` / `.finished_loading` | | `PlayerCloseToMHQ.on_entered` |
| HAB_SHOPPINGCENTRE | `M14_MARLOW_INVESTIGATION\M14_PART_01\M14_PT01` | `BackstagePlayerDetection` do ambiente | `GetToTransit.on_delay_finished` | `PlayerTriggerBox_1.on_entered` | |
| TECH_HUB | `M29_PLAN_B\M29_PART_04\M29_PT_04` | `POSM_SpawnPos1` do ambiente | `Door_MED_3.started_opening`, `PreStartMissionSetup_1.LevelLoaded` | | |
| HAB_AIRPORT | `M32_RACE_TO_FREE_THE_TORRENS\M32_PART_03\M32_PT03` | `AlienSpawnPos1` do ambiente | `PlayerTriggerBox_6.on_entered` | | |

Onde não há link de "ir embora", a troca de fase encerra o Alien junto com todo o resto da fase. O
`tools/hyperactive.py` é esta tabela em código.

## Formato do patch

O `patches/manifest.tsv` tem uma linha por fase, separada por tabs: fase, tamanho original, SHA-256 original,
tamanho com patch, SHA-256 com patch.

O `patches/<FASE>.edits` lista as mudanças no lugar, uma por linha: offset decimal, bytes originais (hexa), bytes
novos (hexa). Linhas começando com `#` são comentários.

O `patches/<FASE>.tail` guarda os bytes crus acrescentados depois do fim original do arquivo. Não existe se nada
for acrescentado.

- **Instalar:** conferir que o SHA-256 do arquivo é o original, gravar cada trecho *novo*, acrescentar o tail e
  conferir o SHA-256 com patch.
- **Desinstalar:** conferir o SHA-256 com patch, truncar no tamanho original, gravar cada trecho *original* e
  conferir o SHA-256 original.

O `tools/check_patches.py` valida o formato: tamanhos, faixas, sobreposições e arquivos órfãos.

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
| 15 A Mensagem | M27_ANESIDORA |
| 16 Transmissão | M29_PLAN_B, M30_CALLING_ALL_TORRENS |
| 17 Desolação | M32_RACE_TO_FREE_THE_TORRENS |
| 18 Um Futuro de Todos | M33_SHOWDOWN |
| 19 Isolamento | M34_EPILOGUE |
