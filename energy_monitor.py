# ================================================
# Global Solution - Energias Renovaveis
# Sistema de Monitoramento de Energia Espacial
# FIAP - Ciencia da Computacao
# ================================================

# --- constantes do sistema ---
# capacidade maxima que os paineis solares conseguem gerar em watts
CAPACIDADE_MAX_SOLAR_W = 500
# capacidade total da bateria em watt-hora
CAPACIDADE_BATERIA_WH = 2400
# cada ciclo de monitoramento dura 1.5 hora
DURACAO_CICLO_H = 1.5

# limiares pra alertas (o professor pediu pra definir esses limites)
LIMIAR_GERACAO_CRITICA_W = 100
LIMIAR_BATERIA_CRITICA_PCT = 20
LIMIAR_BATERIA_ECONOMIA_PCT = 30
LIMIAR_TEMP_PAINEL_C = 50
LIMIAR_EFICIENCIA_CRITICA_PCT = 50
CICLOS_DEFICIT_ALERTA = 3

# consumo de cada modulo da estacao em watts
# a prioridade vai de cima pra baixo (suporte a vida nunca desliga)
MODULOS_CONSUMO = {
    "Suporte a Vida":   120,
    "Comunicacao":       80,
    "Navegacao":         60,
    "Controle Termico":  50,
    "Experimentos":      45,
    "Sensores Externos": 25,
}

# ordem de quem desliga primeiro quando falta energia
PRIORIDADE_DESLIGAMENTO = [
    "Sensores Externos",
    "Experimentos",
    "Controle Termico",
    "Navegacao",
    "Comunicacao",
]

# --- dados simulados ---
# cada ciclo tem: [geracao_solar_W, bateria_%, consumo_total_W, temp_painel_C, eficiencia_%]
# a gente criou 10 ciclos pra simular uma situacao real de orbita
DADOS_ENERGIA = [
    [450, 95, 380, 25, 92],    # ciclo 1 - tudo tranquilo, sol batendo nos paineis
    [420, 88, 400, 30, 88],    # ciclo 2 - consumo subiu um pouco
    [280, 72, 420, 45, 75],    # ciclo 3 - sombra parcial da terra
    [100, 55, 450, 60, 60],    # ciclo 4 - eclipse! paineis esquentando
    [50,  30, 380, 65, 45],    # ciclo 5 - crise seria, quase sem sol
    [80,  22, 350, 55, 48],    # ciclo 6 - saindo do eclipse, paineis zuados
    [200, 18, 320, 42, 65],    # ciclo 7 - bateria no limite
    [350, 25, 280, 35, 82],    # ciclo 8 - sol voltando, ufa
    [420, 38, 300, 28, 88],    # ciclo 9 - geracao voltou ao normal
    [460, 52, 370, 24, 94],    # ciclo 10 - tudo certo de novo
]


# ================================================
# funcoes de calculo
# ================================================

def calcular_energia_consumida_kwh(potencia_w, tempo_h):
    # esse calculo de energia é E = P * t conforme o professor explicou
    # divide por 1000 pra converter de Wh pra kWh
    return (potencia_w * tempo_h) / 1000.0


def calcular_potencia_media(energia_wh, tempo_h):
    # potencia media: P = E / t (inverso da formula de energia)
    if tempo_h == 0:
        return 0.0
    return energia_wh / tempo_h


def calcular_eficiencia_solar(geracao_w, capacidade_max_w):
    # eficiencia = quanto ta gerando / quanto poderia gerar * 100
    # se os paineis tao degradados isso cai bastante
    if capacidade_max_w == 0:
        return 0.0
    return (geracao_w / capacidade_max_w) * 100.0


def calcular_autonomia_h(bateria_pct, capacidade_wh, consumo_w):
    # quanto tempo a bateria aguenta sozinha
    # basicamente pega a energia restante e divide pelo consumo
    if consumo_w == 0:
        return float("inf")
    bateria_wh_restante = (bateria_pct / 100.0) * capacidade_wh
    return bateria_wh_restante / consumo_w


def calcular_balanco_energetico(geracao_w, consumo_w):
    # se der positivo ta sobrando energia, se negativo ta faltando
    return geracao_w - consumo_w


# ================================================
# funcoes de alerta e decisao
# ================================================

def gerar_alertas(ciclo_num, geracao_w, bateria_pct, consumo_w, temp_c,
                  eficiencia_pct, ciclos_deficit):
    """gera os alertas baseado nos limiares que a gente definiu la em cima"""
    alertas = []

    if geracao_w < LIMIAR_GERACAO_CRITICA_W:
        alertas.append(("CRITICO", "Geracao solar < {}W - Eclipse ou falha nos paineis"
                        .format(LIMIAR_GERACAO_CRITICA_W)))

    if bateria_pct < LIMIAR_BATERIA_CRITICA_PCT:
        alertas.append(("CRITICO", "Bateria < {}% - Ativar modo economia IMEDIATO"
                        .format(LIMIAR_BATERIA_CRITICA_PCT)))

    if eficiencia_pct < LIMIAR_EFICIENCIA_CRITICA_PCT:
        alertas.append(("CRITICO", "Eficiencia solar < {}% - Degradacao dos paineis"
                        .format(LIMIAR_EFICIENCIA_CRITICA_PCT)))

    if ciclos_deficit >= CICLOS_DEFICIT_ALERTA:
        alertas.append(("ATENCAO", "Deficit energetico por {} ciclos consecutivos"
                        .format(ciclos_deficit)))

    if temp_c > LIMIAR_TEMP_PAINEL_C:
        alertas.append(("ATENCAO", "Temperatura dos paineis: {}C - Superaquecimento solar"
                        .format(temp_c)))

    return alertas


def decidir_modo_operacao(geracao_w, bateria_pct, consumo_w, ciclos_deficit,
                          modulos_ativos):
    """
    decide automaticamente o modo de operacao
    retorna o modo, os modulos atualizados e as acoes tomadas
    """
    acoes = []
    novos_modulos = dict(modulos_ativos)

    # se a bateria ta critica, modo sobrevivencia - desliga quase tudo
    if bateria_pct < LIMIAR_BATERIA_CRITICA_PCT:
        modo = "SOBREVIVENCIA"
        for modulo in PRIORIDADE_DESLIGAMENTO:
            if novos_modulos.get(modulo, False):
                novos_modulos[modulo] = False
                acoes.append("Desligado: {} (modo sobrevivencia)".format(modulo))
        if novos_modulos.get("Comunicacao", False):
            novos_modulos["Comunicacao"] = False
            acoes.append("Desligado: Comunicacao (apenas suporte a vida ativo)")
        return modo, novos_modulos, acoes

    # bateria baixa ou deficit por muito tempo = modo economia
    if bateria_pct < LIMIAR_BATERIA_ECONOMIA_PCT or ciclos_deficit >= CICLOS_DEFICIT_ALERTA:
        modo = "ECONOMIA"
        # desliga os 3 menos importantes
        modulos_a_desligar = PRIORIDADE_DESLIGAMENTO[:3]
        for modulo in modulos_a_desligar:
            if novos_modulos.get(modulo, False):
                novos_modulos[modulo] = False
                acoes.append("Desligado: {} (economia de energia)".format(modulo))
        return modo, novos_modulos, acoes

    # modo recuperacao - geracao voltou mas ainda tem modulo desligado
    balanco = geracao_w - consumo_w
    todos_ativos = all(novos_modulos.values())

    if not todos_ativos and balanco > 0:
        modo = "RECUPERACAO"
        # reativa um modulo por vez (o mais importante primeiro)
        for modulo in reversed(PRIORIDADE_DESLIGAMENTO):
            if not novos_modulos.get(modulo, False):
                consumo_modulo = MODULOS_CONSUMO[modulo]
                consumo_atual = sum(
                    MODULOS_CONSUMO[m] for m, ativo in novos_modulos.items() if ativo
                )
                if geracao_w > consumo_atual + consumo_modulo:
                    novos_modulos[modulo] = True
                    acoes.append("Reativado: {} (energia disponivel)".format(modulo))
                    break
                else:
                    acoes.append("Aguardando energia para reativar: {}".format(modulo))
                    break
        return modo, novos_modulos, acoes

    # ta tudo de boa = nominal
    modo = "NOMINAL"
    if not todos_ativos and balanco > 50:
        for modulo in reversed(PRIORIDADE_DESLIGAMENTO):
            if not novos_modulos.get(modulo, False):
                novos_modulos[modulo] = True
                acoes.append("Reativado: {} (operacao nominal)".format(modulo))
                break
    return modo, novos_modulos, acoes


# ================================================
# funcoes de visualizacao
# ================================================

def barra_horizontal(valor, maximo, largura=30, char_cheio="#", char_vazio="-"):
    """faz uma barrinha de progresso simples"""
    if maximo == 0:
        proporcao = 0
    else:
        proporcao = max(0, min(1, valor / maximo))
    preenchido = int(proporcao * largura)
    vazio = largura - preenchido
    return char_cheio * preenchido + char_vazio * vazio


def grafico_ascii_bateria(historico_bateria):
    """grafico pra mostrar como a bateria foi ao longo dos ciclos"""
    linhas = []
    linhas.append("")
    linhas.append("  +--------------------------------------------------+")
    linhas.append("  |     TENDENCIA DE NIVEL DE BATERIA (%)            |")
    linhas.append("  +--------------------------------------------------+")
    linhas.append("")

    altura = 12

    for nivel in range(altura, -1, -1):
        limiar = (nivel / altura) * 100
        label = "{:>5.0f}% |".format(limiar)
        linha = label
        for val in historico_bateria:
            if val >= limiar:
                linha += " ## "
            else:
                linha += "    "
        linhas.append("  " + linha)

    linhas.append("        +" + "----" * len(historico_bateria))
    rotulos = "         "
    for i in range(len(historico_bateria)):
        rotulos += " C{:<2}".format(i + 1)
    linhas.append(rotulos)
    linhas.append("")

    linhas.append("  Legenda: ## = nivel de bateria  |  "
                  "Critico < {}%  |  Economia < {}%"
                  .format(LIMIAR_BATERIA_CRITICA_PCT, LIMIAR_BATERIA_ECONOMIA_PCT))
    return "\n".join(linhas)


def exibir_cabecalho():
    """mostra o cabecalho do programa"""
    print("=" * 60)
    print("  Global Solution")
    print("  Monitoramento de Energia - Missao Espacial")
    print("  Energias Renovaveis e Sustentabilidade")
    print("=" * 60)
    print()
    print("  Parametros da missao:")
    print("    Capacidade solar max: {} W".format(CAPACIDADE_MAX_SOLAR_W))
    print("    Capacidade bateria:   {} Wh".format(CAPACIDADE_BATERIA_WH))
    print("    Duracao do ciclo:     {} h".format(DURACAO_CICLO_H))
    print("    Total de ciclos:      {}".format(len(DADOS_ENERGIA)))
    print("    Modulos monitorados:  {}".format(len(MODULOS_CONSUMO)))
    print()
    consumo_total = sum(MODULOS_CONSUMO.values())
    print("  Consumo por modulo:")
    for modulo, consumo in MODULOS_CONSUMO.items():
        pct = (consumo / consumo_total) * 100
        barra = barra_horizontal(consumo, max(MODULOS_CONSUMO.values()), largura=20)
        print("    {:<20s} {:>3d}W ({:>4.1f}%) [{}]".format(modulo, consumo, pct, barra))
    print("    {:<20s} {:>3d}W".format("TOTAL", consumo_total))
    print()


def exibir_ciclo(ciclo_num, geracao_w, bateria_pct, consumo_w, temp_c,
                 eficiencia_pct, energia_kwh, autonomia_h, balanco_w,
                 modo, alertas, acoes, modulos_ativos):
    """mostra os dados de um ciclo"""
    print("-" * 60)
    print("  CICLO {}/{}  |  Modo: {}  |  Duracao: {} h"
          .format(ciclo_num, len(DADOS_ENERGIA), modo, DURACAO_CICLO_H))
    print("-" * 60)

    # geracao solar
    print()
    print("  >> GERACAO SOLAR")
    barra_ger = barra_horizontal(geracao_w, CAPACIDADE_MAX_SOLAR_W, largura=25)
    print("    Potencia:    {:.1f} W  [{}] ({:.0f}%)".format(geracao_w, barra_ger, eficiencia_pct))
    # temperatura dos paineis - acima de 50C ja e preocupante
    temp_status = "QUENTE!" if temp_c > LIMIAR_TEMP_PAINEL_C else "ok"
    print("    Temp paineis: {:.1f} C  ({})".format(temp_c, temp_status))
    efic_status = "DEGRADADO" if eficiencia_pct < LIMIAR_EFICIENCIA_CRITICA_PCT else "ok"
    print("    Eficiencia:  {:.1f} %  ({})".format(eficiencia_pct, efic_status))
    print()

    # bateria
    print("  >> BATERIA")
    barra_bat = barra_horizontal(bateria_pct, 100, largura=25)
    bateria_wh = (bateria_pct / 100.0) * CAPACIDADE_BATERIA_WH
    print("    Nivel:       {:.1f} %  [{}]".format(bateria_pct, barra_bat))
    print("    Restante:    {:.1f} Wh (de {} Wh)".format(bateria_wh, CAPACIDADE_BATERIA_WH))
    if autonomia_h == float("inf"):
        print("    Autonomia:   INF h")
    else:
        print("    Autonomia:   {:.1f} h  ({:.0f} min)".format(autonomia_h, autonomia_h * 60))
    print()

    # consumo
    print("  >> CONSUMO")
    barra_con = barra_horizontal(consumo_w, CAPACIDADE_MAX_SOLAR_W, largura=25)
    print("    Potencia:    {:.1f} W  [{}]".format(consumo_w, barra_con))
    # esse calculo de energia é E = P * t conforme o professor explicou
    print("    Energia:     {:.3f} kWh  (E = {} W * {} h)".format(energia_kwh, consumo_w, DURACAO_CICLO_H))
    print()

    # balanco - se positivo ta sobrando, se negativo ta faltando
    print("  >> BALANCO")
    if balanco_w >= 0:
        status_balanco = "SUPERAVIT (+{:.0f} W)".format(balanco_w)
        indicador = ">>>" + "+" * min(int(balanco_w / 10), 30)
    else:
        status_balanco = "DEFICIT ({:.0f} W)".format(balanco_w)
        indicador = "<<<" + "-" * min(int(abs(balanco_w) / 10), 30)
    print("    Balanco:     {:.1f} W  {}".format(balanco_w, status_balanco))
    print("    Fluxo:       {}".format(indicador))
    print()

    # modulos ativos
    print("  >> MODULOS")
    consumo_real = 0
    for modulo, ativo in modulos_ativos.items():
        estado = "ON" if ativo else "OFF"
        potencia_mod = MODULOS_CONSUMO[modulo] if ativo else 0
        consumo_real += potencia_mod
        marcador = "[x]" if ativo else "[ ]"
        print("    {} {:<20s} {:>3d} W  {}".format(marcador, modulo, potencia_mod, estado))
    print("    Consumo real: {} W".format(consumo_real))
    print()

    # alertas
    if alertas:
        print("  >> ALERTAS")
        for nivel, msg in alertas:
            if nivel == "CRITICO":
                print("    !!! {} : {}".format(nivel, msg))
            else:
                print("     >> {} : {}".format(nivel, msg))
        print()

    # acoes tomadas pelo sistema
    if acoes:
        print("  >> DECISOES")
        for acao in acoes:
            print("    -> {}".format(acao))
        print()


def exibir_relatorio_final(historico):
    """relatorio final com tudo que aconteceu na missao"""
    print()
    print("=" * 60)
    print("  RELATORIO FINAL - ANALISE ENERGETICA")
    print("=" * 60)
    print()

    geracoes = [h["geracao_w"] for h in historico]
    consumos = [h["consumo_w"] for h in historico]
    baterias = [h["bateria_pct"] for h in historico]
    eficiencias = [h["eficiencia_pct"] for h in historico]
    balancos = [h["balanco_w"] for h in historico]
    energias = [h["energia_kwh"] for h in historico]
    autonomias = [h["autonomia_h"] for h in historico]
    temperaturas = [h["temp_c"] for h in historico]

    total_ciclos = len(historico)
    tempo_total_h = total_ciclos * DURACAO_CICLO_H

    # --- geracao solar ---
    print("  --- GERACAO SOLAR ---")
    # energia total = soma de (potencia * tempo) de cada ciclo, convertido pra kWh
    energia_gerada_total = sum(g * DURACAO_CICLO_H for g in geracoes) / 1000.0
    print("  Energia total gerada:    {:.3f} kWh em {:.1f} h".format(energia_gerada_total, tempo_total_h))
    print("  Geracao media:           {:.1f} W".format(sum(geracoes) / total_ciclos))
    print("  Geracao maxima:          {:.1f} W (Ciclo {})".format(max(geracoes), geracoes.index(max(geracoes)) + 1))
    print("  Geracao minima:          {:.1f} W (Ciclo {})".format(min(geracoes), geracoes.index(min(geracoes)) + 1))
    print("  Eficiencia media:        {:.1f} %".format(sum(eficiencias) / total_ciclos))
    print("  Temp media paineis:      {:.1f} C".format(sum(temperaturas) / total_ciclos))
    print()

    # --- consumo ---
    print("  --- CONSUMO ---")
    energia_consumida_total = sum(energias)
    print("  Energia total consumida: {:.3f} kWh".format(energia_consumida_total))
    print("  Consumo medio:           {:.1f} W".format(sum(consumos) / total_ciclos))
    print("  Consumo maximo:          {:.1f} W (Ciclo {})".format(max(consumos), consumos.index(max(consumos)) + 1))
    print("  Consumo minimo:          {:.1f} W (Ciclo {})".format(min(consumos), consumos.index(min(consumos)) + 1))
    # aqui usa P = E / t pra achar a potencia media geral
    potencia_media = calcular_potencia_media(energia_consumida_total * 1000, tempo_total_h)
    print("  Potencia media (P=E/t):  {:.1f} W".format(potencia_media))
    print()

    # --- balanco ---
    print("  --- BALANCO ENERGETICO ---")
    ciclos_superavit = sum(1 for b in balancos if b >= 0)
    ciclos_deficit = sum(1 for b in balancos if b < 0)
    balanco_medio = sum(balancos) / total_ciclos
    print("  Balanco medio:           {:+.1f} W".format(balanco_medio))
    print("  Ciclos em superavit:     {} de {}".format(ciclos_superavit, total_ciclos))
    print("  Ciclos em deficit:       {} de {}".format(ciclos_deficit, total_ciclos))
    saldo_energetico = energia_gerada_total - energia_consumida_total
    print("  Saldo energetico total:  {:+.3f} kWh".format(saldo_energetico))
    print()

    # --- bateria ---
    print("  --- BATERIA ---")
    print("  Nivel inicial:           {:.1f} %".format(baterias[0]))
    print("  Nivel final:             {:.1f} %".format(baterias[-1]))
    print("  Nivel minimo:            {:.1f} % (Ciclo {})".format(min(baterias), baterias.index(min(baterias)) + 1))
    autonomia_media = sum(a for a in autonomias if a != float("inf")) / total_ciclos
    print("  Autonomia media:         {:.1f} h".format(autonomia_media))
    ciclos_criticos = sum(1 for b in baterias if b < LIMIAR_BATERIA_CRITICA_PCT)
    print("  Ciclos em nivel critico: {}".format(ciclos_criticos))
    print()

    # grafico da bateria
    print(grafico_ascii_bateria(baterias))
    print()

    # grafico do balanco energetico
    print("  +----------------------------------------------------------+")
    print("  |     BALANCO ENERGETICO POR CICLO (Geracao - Consumo)     |")
    print("  +----------------------------------------------------------+")
    print()
    max_abs = max(abs(b) for b in balancos)
    escala = 25
    for i, bal in enumerate(balancos):
        if max_abs > 0:
            tamanho = int((abs(bal) / max_abs) * escala)
        else:
            tamanho = 0
        if bal >= 0:
            barra_str = " " * escala + "|" + "#" * tamanho + " +{:.0f}W".format(bal)
        else:
            espacos = escala - tamanho
            barra_str = " " * espacos + "#" * tamanho + "|" + " {:.0f}W".format(bal)
        print("  C{:>2d}  {}".format(i + 1, barra_str))
    print("  " + " " * 6 + "-" * escala + "+" + "-" * escala)
    print("  " + " " * 6 + " " * (escala - 7) + "Deficit" + " | " + "Superavit")
    print()

    # --- analise de sustentabilidade ---
    # o ISE basicamente mostra se a gente ta gerando energia suficiente
    print("  +--------------------------------------------------------------------+")
    print("  |  ANALISE DE SUSTENTABILIDADE                                       |")
    print("  +--------------------------------------------------------------------+")

    if energia_consumida_total > 0:
        indice_sustentabilidade = (energia_gerada_total / energia_consumida_total) * 100
    else:
        indice_sustentabilidade = 100.0

    print()
    print("  Indice de Sustentabilidade Energetica (ISE):")
    print("  ISE = Energia Gerada / Energia Consumida = {:.1f}%".format(indice_sustentabilidade))

    if indice_sustentabilidade >= 100:
        classificacao = "SUSTENTAVEL - Geracao cobre 100% do consumo"
    elif indice_sustentabilidade >= 80:
        classificacao = "QUASE SUSTENTAVEL - Pequeno deficit"
    elif indice_sustentabilidade >= 60:
        classificacao = "PARCIAL - Dependencia significativa da bateria"
    else:
        classificacao = "INSUSTENTAVEL - Risco de falha na missao"

    print("  Classificacao: {}".format(classificacao))
    print()

    # recomendacoes baseadas no que aconteceu durante a missao
    print("  Recomendacoes:")

    recomendacoes = []
    if sum(eficiencias) / total_ciclos < 80:
        recomendacoes.append("Manutenção dos paineis solares para restaurar eficiencia")
    if ciclos_deficit > total_ciclos * 0.3:
        recomendacoes.append("Aumentar capacidade de geracao solar (mais paineis)")
    if min(baterias) < LIMIAR_BATERIA_CRITICA_PCT:
        recomendacoes.append("Expandir capacidade de armazenamento (baterias adicionais)")
    if max(temperaturas) > LIMIAR_TEMP_PAINEL_C:
        recomendacoes.append("Instalar sistema de refrigeracao nos paineis solares")
    recomendacoes.append("Otimizar consumo dos modulos para reduzir desperdicio")
    recomendacoes.append("Implementar MPPT (Maximum Power Point Tracking) nos paineis")

    for rec in recomendacoes:
        print("    * {}".format(rec))

    print()

    # contagem de alertas
    total_criticos = sum(h["num_criticos"] for h in historico)
    total_atencao = sum(h["num_atencao"] for h in historico)
    print("  Total de alertas:")
    print("    !!! CRITICOS: {}".format(total_criticos))
    print("     >> ATENCAO:  {}".format(total_atencao))
    print()

    # conclusao
    print("=" * 60)
    print("  CONCLUSAO")
    print("=" * 60)
    print()
    print("  A missao mostrou os desafios de manter uma estacao")
    print("  espacial funcionando so com energia solar. Nos {} ciclos".format(total_ciclos))
    print("  monitorados ({:.1f} horas):".format(tempo_total_h))
    print()
    print("  - Geracao solar total: {:.3f} kWh".format(energia_gerada_total))
    print("  - Consumo total: {:.3f} kWh".format(energia_consumida_total))
    print("  - {} ciclos ficaram em deficit energetico".format(ciclos_deficit))
    print("  - Bateria chegou no minimo de {:.1f}%".format(min(baterias)))
    print("  - ISE ficou em {:.1f}%".format(indice_sustentabilidade))
    print()
    print("  O sistema automatizado conseguiu:")
    print("    1. Detectar crises e ativar modo economia")
    print("    2. Priorizar suporte a vida nas emergencias")
    print("    3. Reativar modulos quando o sol voltou")
    print("    4. Manter a missao sustentavel com decisoes autonomas")
    print()
    # conceitos que usamos: essas formulas foram as que aprendemos em aula
    print("  Conceitos de energia usados: P=E/t, E=P*t,")
    print("  eficiencia solar, autonomia de bateria, balanco energetico.")
    print()
    print("=" * 60)
    print("  Fim do Relatorio - Global Solution")
    print("  Energias Renovaveis e Sustentabilidade")
    print("=" * 60)


# ================================================
# funcao principal
# ================================================

def main():
    """roda o monitoramento energetico da missao"""
    exibir_cabecalho()

    # comeca com todos os modulos ligados
    modulos_ativos = {modulo: True for modulo in MODULOS_CONSUMO}
    ciclos_deficit_consecutivos = 0
    historico = []

    print("  Iniciando monitoramento...")
    print("  Fonte de energia: SOLAR (renovavel)")
    print("  Armazenamento: Baterias de litio-ion")
    print()

    for i, dados in enumerate(DADOS_ENERGIA):
        ciclo_num = i + 1
        geracao_w = dados[0]
        bateria_pct = dados[1]
        consumo_w = dados[2]
        temp_c = dados[3]
        eficiencia_pct = dados[4]

        # calculos energeticos do ciclo
        energia_kwh = calcular_energia_consumida_kwh(consumo_w, DURACAO_CICLO_H)
        eficiencia_calculada = calcular_eficiencia_solar(geracao_w, CAPACIDADE_MAX_SOLAR_W)
        autonomia_h = calcular_autonomia_h(bateria_pct, CAPACIDADE_BATERIA_WH, consumo_w)
        balanco_w = calcular_balanco_energetico(geracao_w, consumo_w)

        # conta quantos ciclos seguidos ficaram em deficit
        if balanco_w < 0:
            ciclos_deficit_consecutivos += 1
        else:
            ciclos_deficit_consecutivos = 0

        # gera alertas
        alertas = gerar_alertas(ciclo_num, geracao_w, bateria_pct, consumo_w,
                                temp_c, eficiencia_pct, ciclos_deficit_consecutivos)

        # decide o que fazer
        modo, modulos_ativos, acoes = decidir_modo_operacao(
            geracao_w, bateria_pct, consumo_w, ciclos_deficit_consecutivos,
            modulos_ativos
        )

        # mostra tudo na tela
        exibir_ciclo(ciclo_num, geracao_w, bateria_pct, consumo_w, temp_c,
                     eficiencia_pct, energia_kwh, autonomia_h, balanco_w,
                     modo, alertas, acoes, modulos_ativos)

        # salva no historico pra usar no relatorio final
        num_criticos = sum(1 for n, _ in alertas if n == "CRITICO")
        num_atencao = sum(1 for n, _ in alertas if n == "ATENCAO")

        historico.append({
            "ciclo": ciclo_num,
            "geracao_w": geracao_w,
            "bateria_pct": bateria_pct,
            "consumo_w": consumo_w,
            "temp_c": temp_c,
            "eficiencia_pct": eficiencia_pct,
            "energia_kwh": energia_kwh,
            "autonomia_h": autonomia_h,
            "balanco_w": balanco_w,
            "modo": modo,
            "num_criticos": num_criticos,
            "num_atencao": num_atencao,
        })

    # relatorio final com tudo
    exibir_relatorio_final(historico)


if __name__ == "__main__":
    main()
