import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from coletor.privacidade import limpar_nome_empresa  # noqa: E402


def test_nome_de_mei_sem_cpf():      # CPF fictício, com dígitos verificadores válidos
    assert limpar_nome_empresa("FULANO DE TAL 11144477735") == "FULANO DE TAL ***.444.777-**"
    assert limpar_nome_empresa("FULANO DE TAL 111.444.777-35 PJ") == "FULANO DE TAL ***.444.777-** PJ"
    assert limpar_nome_empresa("FULANO DE TAL 1144477735") == "FULANO DE TAL ***"
    assert limpar_nome_empresa("PADARIA 24 HORAS LTDA") == "PADARIA 24 HORAS LTDA"
