# Global Solution - Energias Renovaveis e Sustentabilidade

## Monitoramento de Energia em Missao Espacial

### Sobre o projeto

O objetivo desse projeto é simular um sistema de monitoramento de energia pra uma estacao espacial que usa energia solar. A gente simulou 10 ciclos orbitais pra ver como a estacao lida com falta de sol (tipo quando entra em eclipse), bateria acabando, paineis superaquecendo, etc.

A ideia principal é que energia solar é renovavel, mas tem o problema da intermitencia - quando a estacao fica na sombra da Terra nao gera nada, e ai precisa depender da bateria. O sistema que a gente fez toma decisoes automaticas pra economizar energia nessas horas.

### Conceitos de energia que usamos

- **Potencia**: P = E / t - taxa de geracao/consumo em Watts
- **Energia**: E = P * t - energia consumida por ciclo em kWh
- **Eficiencia solar**: geracao real / capacidade maxima - quanto os paineis tao rendendo
- **Autonomia**: energia na bateria / consumo - quanto tempo aguenta sem sol
- **Balanco energetico**: geracao - consumo - se ta sobrando ou faltando energia

### Como funciona

O sistema tem 4 modos de operacao:

- **Nominal**: tudo funcionando normal, energia sobrando
- **Economia**: bateria abaixo de 30%, desliga modulos menos importantes
- **Sobrevivencia**: bateria critica (<20%), so mantem suporte a vida
- **Recuperacao**: sol voltou, vai religando os modulos aos poucos

A estacao tem 6 modulos com prioridades diferentes. Suporte a vida nunca desliga. Os outros vao sendo desligados conforme a energia vai faltando, comecando pelos menos importantes (sensores externos, experimentos, etc).

### O que o programa faz

- Monitora 10 ciclos com dados simulados
- Calcula geracao, consumo, balanco, autonomia de bateria
- Gera alertas (CRITICO e ATENCAO)
- Toma decisoes automaticas de ligar/desligar modulos
- Mostra graficos ASCII de bateria e balanco
- No final gera um relatorio com o Indice de Sustentabilidade Energetica (ISE)

### Como rodar

```bash
python energy_monitor.py
```

So precisa de Python 3.6+, nao usa nenhuma biblioteca externa.

### Cenario da simulacao

1. **Ciclos 1-2**: Tudo tranquilo, sol batendo, geracao em ~450W
2. **Ciclos 3-4**: Sombra e depois eclipse, geracao despenca
3. **Ciclos 5-7**: Crise total, bateria quase zerou
4. **Ciclos 8-10**: Sol voltou, sistema se recuperou

### Relacao com energias renovaveis

O projeto mostra os mesmos problemas que a gente tem com energia solar aqui na Terra:
- Sol nao brilha 24h (intermitencia)
- Precisa de bateria pra quando nao tem sol
- Paineis degradam e esquentam
- Sem um sistema inteligente de gestao, a energia acaba rapido

### Disciplina

Solucoes em Energias Renovaveis e Sustentaveis - FIAP

### Entrega

09/06/2026
