class Produto:
    def __init__(self, nomeProduto, preco):
        self.preco = preco
        self.nomeProduto = nomeProduto

    @property
    def preco(self):
        return self._preco

class itemPedido:
    def __init__(self, quantidade, produto):
        self.produto = produto
        self.quantidade = quantidade
        self.valor = quantidade * produto.preco