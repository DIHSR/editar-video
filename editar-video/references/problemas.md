# Solução de problemas

Índice: [Instalação](#instalação) · [Análise](#análise) · [Montagem](#montagem) · [Resultado](#resultado) · [Desinstalar](#desinstalar)

As ferramentas ficam em `%USERPROFILE%\.editar-video`. Quando algo inesperado acontece, o detalhe técnico vai para `erro.log` nessa pasta, e os avisos internos das bibliotecas, para `registro.txt`. Leia o arquivo antes de tentar de novo. Conserte a causa; não repita o mesmo comando mais de duas vezes esperando outro resultado.

## Instalação

| Sinal | Causa provável | O que fazer |
|---|---|---|
| "não consegui baixar" | internet caiu ou rede de empresa bloqueia | rodar `instalar` de novo; ele continua. Em rede de empresa, tentar na internet de casa |
| "veio diferente do esperado" | o site oficial trocou o arquivo ou a rede altera downloads | não contorne essa checagem: ela protege a pessoa. Baixar a versão mais nova da skill ou tentar em outra internet |
| "a conexão caiu; continuando" | internet instável | nada: ele continua sozinho de onde parou |
| falta espaço | modo completo pede 18 GB, o leve 5 GB | liberar espaço ou instalar com `instalar -Modo leve` |
| "driver antigo" | placa NVIDIA sem atualização | atualizar em nvidia.com/drivers e rodar `diagnostico`; ou usar o modo leve |
| antivírus bloqueia | cópia nova de programa | não desligue o antivírus. Mostre à pessoa qual arquivo foi barrado e deixe que ela decida |
| "execução de scripts foi desabilitada" | regra da empresa no Windows | só o responsável pelo computador pode liberar |
| Mac ou Linux | ainda não há versão | explicar que hoje a skill só funciona no Windows 10 e 11 |

## Análise

| Sinal | O que fazer |
|---|---|
| não ouviu fala | conferir se o vídeo tem som. Se a voz está em outro arquivo, juntar antes |
| palavras erradas | corrigir em `correcoes`. Se for quase tudo, o som está ruim: avise que a legenda vai exigir revisão |
| nenhum gesto encontrado | não usar `objeto`, `traco` e `dedos`. Sugerir na próxima gravação: mão inteira visível, palma virada para a câmera, gesto por 2 segundos |
| recado não encontrado | a transcrição pode ter ouvido outra coisa. Procurar na `transcricao.txt` e cortar à mão com `cortes` |
| nova gravação com o mesmo nome | a análise percebe e refaz tudo |

## Montagem

| Sinal | O que fazer |
|---|---|
| "placa de vídeo ficou sem memória" | fechar jogos, navegador e outros editores; rodar de novo |
| "faltou memória no computador" | o mesmo |
| muito lento | conferir se o notebook está na tomada. Trocar `fundo_azul` para `"nunca"` e tirar `aneis`, `atras` e `contorno`, que são os mais pesados |
| parou no meio ou o computador reiniciou | rodar o mesmo comando; só o que falta é feito |
| erro em uma animação | ver `animacoes/erro.log` no projeto. Quase sempre é texto com símbolo incomum: simplificar o texto |

## Resultado

| Sinal | O que fazer |
|---|---|
| contorno da pessoa falhando | tirar os efeitos de fundo desse trecho ou mudar para um momento com menos movimento |
| painel perto demais do rosto | trocar o `lado` ou usar uma animação de tela cheia |
| número no dedo errado | tirar `dedos` e usar `lista` |
| fala cortada seca | aumentar `pausa_maxima` ou mudar a palavra do corte |
| "Fala diferente do esperado" | ouvir o trecho. Pode ser só a transcrição escutando de outro jeito; compare com o original antes de mexer |
| som fora de sincronia no original | a skill mantém o que veio. Avisar a pessoa |
| imagem parada | pôr `seguindo` ou um efeito no trecho |

## Desinstalar

Apagar a pasta `%USERPROFILE%\.editar-video` remove todas as ferramentas e o estilo guardado. Para remover a skill, apagar `%USERPROFILE%\.claude\skills\editar-video`. Só faça isso se a pessoa pedir, e confirme antes.
