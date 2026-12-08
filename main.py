import os
from pathlib import Path

from dotenv import load_dotenv
from playwright.sync_api import Page, TimeoutError, expect, sync_playwright

from data import retorna_reservas
from helpers import retorna_data_reserva

DIRETORIO_BASE = Path(__file__).resolve().parent
load_dotenv(DIRETORIO_BASE / ".env")

USUARIO_SEI = os.getenv("SEI_USUARIO")
SENHA_SEI = os.getenv("SEI_SENHA")

if not USUARIO_SEI or not SENHA_SEI:
    raise ValueError("Credenciais SEI_USUARIO ou SEI_SENHA ausentes no arquivo .env.")


def aguardar_carregamento(pagina: Page, timeout: int = 15000) -> None:
    """Aguarda a cortina AJAX do RichFaces desaparecer antes da próxima interação."""
    cortina_ajax = pagina.locator('[id="panelStatusCarregandoTopoShadowDiv"]')
    cortina_ajax.wait_for(state="hidden", timeout=timeout)


def executar_reservas() -> None:
    caminho_planilha = DIRETORIO_BASE / "RESERVAS.xlsx"
    lista_reservas = retorna_reservas(caminho_planilha)

    with sync_playwright() as pw:
        navegador = pw.chromium.launch()
        contexto = navegador.new_context()
        pagina_1 = contexto.new_page()

        pagina_1.goto("https://sei.pentagonoedu.com.br")

        # Login
        pagina_1.get_by_role("textbox", name="Usuário").fill(USUARIO_SEI)
        pagina_1.get_by_role("textbox", name="Senha").fill(SENHA_SEI)
        pagina_1.get_by_role("link", name="Entrar").click()

        # Dispensa pop-up de anúncio caso apareça
        try:
            botao_anuncio = pagina_1.get_by_role("link", name="Entendi")
            botao_anuncio.wait_for(state="visible", timeout=3000)
            botao_anuncio.click()
        except TimeoutError:
            pass

        # Acesso direto ao formulário de ocorrência patrimonial
        pagina_1.goto(
            "https://sei.pentagonoedu.com.br/visaoAdministrativo/patrimonio/ocorrenciaPatrimonioForm.xhtml"
        )
        aguardar_carregamento(pagina_1)

        for indice, reserva in enumerate(lista_reservas, start=1):
            print(f"[{indice}/{len(lista_reservas)}] Reservando {reserva['sala']} - {reserva['professor']} ({reserva['dia']})...")

            # Tipo de ocorrência
            pagina_1.locator('[id="form:tipoOcorrencia"]').select_option("RESERVA_LOCAL")
            aguardar_carregamento(pagina_1)

            # Motivo da reserva (imune à mudança de ID dinâmico do JSF)
            campo_motivo = pagina_1.locator("textarea:visible")
            expect(campo_motivo).to_be_visible(timeout=10000)
            campo_motivo.fill(reserva["motivo"])

            # Busca e seleção do professor
            pagina_1.locator(
                '[id="form:consultasolicitanteEmprestimo:consultasolicitanteEmprestimo"]'
            ).click()
            aguardar_carregamento(pagina_1)

            campo_professor = pagina_1.locator('[id="formFuncionario:valorConsultaFuncionario"]')
            campo_professor.fill(reserva["professor"])
            pagina_1.locator('[id="formFuncionario:btnConsultarFuncionario"]').click()
            aguardar_carregamento(pagina_1)

            professor_retornado = pagina_1.locator(
                'a[id^="formFuncionario:funcionarioVOs:0:"]:has(svg[data-icon="check"])'
            )
            expect(professor_retornado).to_be_visible(timeout=15000)
            professor_retornado.click()
            aguardar_carregamento(pagina_1)

            # Busca e seleção da sala
            pagina_1.locator(
                '[id="form:consultaDadosLocalReservado:consultaDadosLocalReservado"]'
            ).click()
            aguardar_carregamento(pagina_1)

            campo_sala = pagina_1.locator('[id="formLocalReservado:valorConsultaLocal"]')
            campo_sala.fill(reserva["sala"])
            pagina_1.locator('[id="formLocalReservado:btnConsultarlocalArmazenamentoVOs"]').click()
            aguardar_carregamento(pagina_1)

            sala_encontrada = pagina_1.locator(
                'a[id^="formLocalReservado:localAReservarVOs:0:"]:has(svg[data-icon="check"])'
            )
            expect(sala_encontrada).to_be_visible(timeout=15000)
            sala_encontrada.click()
            aguardar_carregamento(pagina_1)

            # Data e horário
            data_reserva = retorna_data_reserva(reserva["dia"])
            pagina_1.locator('[id="form:dataReserva:dataReserva"]').fill(data_reserva)
            pagina_1.locator('[id="form:horaInicio"]').fill("19:00")
            pagina_1.locator('input[name="form:horaFim"]').fill("21:50")

            # Gravação e preparação para o próximo registro
            pagina_1.get_by_role("link", name="Gravar").click()
            aguardar_carregamento(pagina_1)

            expect(
                pagina_1.locator("div").filter(has_text="Dados Gravados com Sucesso").nth(4)
            ).to_be_visible(timeout=15000)

            pagina_1.get_by_role("link", name="Novo").click()
            aguardar_carregamento(pagina_1)

        contexto.close()
        navegador.close()


if __name__ == "__main__":
    executar_reservas()