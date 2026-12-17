# Falhas e correções

| Data | O que quebrou | Menor correção | Tipo |
|---|---|---|---|
| 2026-12-17 | Nota do fornecedor dava erro 500 quando trazia um ingrediente apagado do cadastro | Apagar também a ligação em `de_para`; receita com ingrediente inexistente impede ligar, com a explicação | prompt |
| 2026-12-17 | Mesa ou prato apagado do `restaurante.json` continuava na casa depois da primeira vez | Ao ligar, sem mesa aberta, o que saiu do arquivo sai do banco (`src/base.py`), com teste | prompt |
| 2026-12-16 | Câmera: quem limpava a mesa gerava o alerta "sentaram em mesa sem limpar" em toda troca de mesa | Gente em mesa a limpar não avisa; ao liberar a mesa, a contagem recomeça | prompt |
| 2026-12-16 | A palavra "null" aparecia na tela quando um pedaço era opcional | Função `trocar` em `web/app.js`, que pula o vazio; o teste de navegador procura "null" | prompt |
| 2026-12-16 | A observação do prato sumia quando a tela se atualizava | Observação guardada fora da tela, em `web/mesa.js` | prompt |
| 2026-12-16 | XML com valor infinito e número gigante no lugar de um id davam erro 500 | Validação e resposta 422 | prompt |
