Ok, certo. Vamos começar a criar nosso gerador de nomes.
Esse gerador de nomes vai tanto para o Indice (onde fica o indice do jogador) como para a sessão do mestre.
Porém a ideia do gerador é ser simples e direto, quando o jogador/mestre clicar nele aparecerá masculino ou feminino e alcunha. O masculino gerará um nome aleatório masculino de todo o Json, e o feminino também da mesma forma porém na lista dos femininos (vamos abstratir as opções de etnias e raças em prol da velocidade de geração)
A ideia é gerar nome e sobrenome, porém o sobrenome será outro nome completamente aleatório da tabela (dando uma variedade absurda de possibilidades de nomes gerados)

Agora sobre os sobrenomes que já tem no JSON, se você reparar, eles se assemelham mais com "alcunhas" que de fato sobrenomes, primeiro quero que retire eles de sobrenomes e coloque no campo de alcunhas. Segundo, você traduzirá eles, para deixarmos as alcunhas em portugues. Ai vamos ter um terceiro campo chamado de alcunhas, para caso o jogador queira gerar.


** EM HIPOTESE ALGUMA ESSE ARQUIVO DEVE SER LEVADO EM CONSIDERAÇÃO PARA A IA CRIAR OU USAR COMO BASE QUALQUER LEITURA DO PROJETO, ESSE ARQUIVO SERVE APENAS UMA BASE DE ANOTAÇÕES DE IDEIAS E PROMPTS QUE O USUARIO USARÁ FUTURAMENTE **
