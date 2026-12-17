"""Pix copia e cola (BR Code estático com valor). Não confirma pagamento: isso vem do banco ou do caixa."""
import re
import unicodedata


def _limpo(texto, tamanho):
    s = unicodedata.normalize('NFD', texto)
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^A-Za-z0-9 ]', '', s).strip()[:tamanho] or 'RESTAURANTE'


def _campo(ident, valor):
    return f'{ident}{len(valor):02d}{valor}'


def crc16(texto):
    crc = 0xFFFF
    for byte in texto.encode():
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return f'{crc:04X}'


def copia_e_cola(chave, nome, cidade, centavos, txid):
    corpo = (_campo('00', '01') + _campo('26', _campo('00', 'br.gov.bcb.pix') + _campo('01', chave)) +
             _campo('52', '0000') + _campo('53', '986') + _campo('54', f'{centavos // 100}.{centavos % 100:02d}') +
             _campo('58', 'BR') + _campo('59', _limpo(nome, 25)) + _campo('60', _limpo(cidade, 15)) +
             _campo('62', _campo('05', re.sub(r'[^A-Za-z0-9]', '', txid)[:25])) + '6304')
    return corpo + crc16(corpo)
