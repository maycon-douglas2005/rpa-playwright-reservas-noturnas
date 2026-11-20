import datetime


DIAS_SEMANA_OFFSET = {
    "SEG": 0,
    "TER": 1,
    "QUA": 2,
    "QUI": 3,
    "SEX": 4,
}


def retorna_data_reserva(dia: str) -> str:
    """
    Recebe a sigla do dia da semana ('SEG' a 'SEX') e retorna a data exata
    da semana seguinte formatada como 'DD/MM/YYYY'.
    """
    dia_normalizado = str(dia).strip().upper()

    if dia_normalizado not in DIAS_SEMANA_OFFSET:
        raise ValueError(f"Dia da semana inválido na planilha: '{dia}'")

    hoje = 16 #datetime.date.today()
    dias_ate_proxima_segunda = 7 - hoje.weekday()
    proxima_segunda = hoje + datetime.timedelta(days=dias_ate_proxima_segunda)

    data_reserva = proxima_segunda + datetime.timedelta(
        days=DIAS_SEMANA_OFFSET[dia_normalizado]
    )

    return data_reserva.strftime("%d/%m/%Y")