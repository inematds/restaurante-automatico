"""Um dia de movimento inventado, para ver as telas cheias. Passa pelas mesmas regras do uso real."""
from datetime import timedelta


def movimentar(casa):
    if casa.um('SELECT id FROM estadias LIMIT 1'):
        return
    real = casa.agora
    inicio = real()
    atraso = [0]
    casa.agora = lambda: inicio - timedelta(minutes=atraso[0])

    def servir(estadia_id, ate='entregue'):
        ordem = ['novo', 'preparando', 'pronto', 'entregue']
        for it in casa.todos("SELECT id,status FROM itens WHERE estadia_id=? AND status<>'entregue'", estadia_id):
            for _ in range(ordem.index(ate) - ordem.index(it['status'])):
                casa.avancar(it['id'])

    fechadas = [('m3', 'Ana', 3, [('file-parm', 2), ('massa-creme', 1), ('limonada', 3)], 'pix'),
                ('m1', 'Bruno', 2, [('frango-limao', 2), ('agua', 2), ('mousse', 1)], 'cartao'),
                ('m5', 'Carla', 6, [('bruschetta', 2), ('file-parm', 4), ('massa-creme', 2), ('limonada', 6)], 'pix'),
                ('v1', 'Davi', 4, [('salada', 2), ('frango-limao', 3), ('limonada', 4)], 'dinheiro')]
    for n, (mesa, nome, pessoas, itens, forma) in enumerate(fechadas):
        atraso[0] = 130 - n * 8
        s = casa.abrir_pela_equipe(mesa, nome, pessoas)
        casa.pedir(s['chave'], [{'prato': p, 'qtd': q} for p, q in itens])
        atraso[0] -= 14 + n
        servir(s['estadia'])
        atraso[0] -= 30
        casa.receber(s['estadia'], casa.conta(casa._estadia(s['chave']))['falta'], forma)
        casa.encerrar(s['chave'])
        if mesa != 'v1':
            casa.mesa_limpa(mesa)
    atraso[0] = 26
    a = casa.abrir_pela_equipe('m3', 'Elisa', 4)
    casa.pedir(a['chave'], [{'prato': 'file-parm', 'qtd': 1, 'obs': 'sem queijo'}, {'prato': 'frango-limao', 'qtd': 2}])
    atraso[0] = 12
    b = casa.abrir_pela_equipe('m1', 'Fábio', 2)
    casa.pedir(b['chave'], [{'prato': 'massa-creme', 'qtd': 2}, {'prato': 'limonada', 'qtd': 2}])
    servir(b['estadia'], 'pronto')
    atraso[0] = 4
    c = casa.abrir_pela_equipe('m5', 'Gil', 5)
    casa.pedir(c['chave'], [{'prato': 'bruschetta', 'qtd': 2}, {'prato': 'agua', 'qtd': 5}])
    casa.chamar(c['chave'], 'Tirar uma dúvida')
    casa.perda('tomate', 800, 'caixa amassada')
    casa.nova_conta('Aluguel', 680000, (inicio.date() + timedelta(days=5)).isoformat())
    casa.nova_conta('Energia', 148000, (inicio.date() + timedelta(days=2)).isoformat())
    casa.agora = real
