class Pedido:
    def __init__(self, numero, cliente):
        self.numero = numero
        self.cliente = cliente
        self._estado = "Pendente"

    @property
    def estado(self):
        return self._estado

    def alterar_estado(self, novo_estado):
        estados_validos = [
            "Pendente",
            "Processando",
            "Enviado",
            "Entregue",
            "Cancelado"
        ]

        if novo_estado not in estados_validos:
            print("Estado inválido.")
            return

        self._estado = novo_estado