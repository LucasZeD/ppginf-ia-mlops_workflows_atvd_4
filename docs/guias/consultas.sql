-- Executar em uma conexão SQLite vazia a partir da raiz do repositório.
ATTACH DATABASE 'dados/silver/radar.sqlite' AS silver;
ATTACH DATABASE 'dados/gold/radar.sqlite' AS gold;

-- Conferir a quantidade de observações e a unicidade de cada modelo no dia.
SELECT reference_date, count(*) AS linhas, count(DISTINCT model_id) AS modelos
FROM silver.model_snapshots GROUP BY reference_date;

-- Comparar as maiores altas de dias consecutivos com a tendência do Hub.
SELECT category, model_id, downloads, delta, growth_pct, trending_score
FROM gold.crescimento
WHERE reference_date = (SELECT max(reference_date) FROM gold.indicadores)
ORDER BY delta DESC, model_id LIMIT 10;

-- Procurar destaques de imagem fora do grupo dos mais baixados.
WITH classificados AS (
    SELECT *, row_number() OVER (ORDER BY downloads DESC, likes DESC, model_id) AS posicao
    FROM gold.indicadores WHERE category = 'text-to-image'
      AND reference_date = (SELECT max(reference_date) FROM gold.indicadores)
)
SELECT model_id, posicao, trending_score, descricao
FROM classificados WHERE posicao > 10 AND trending_score > 0
ORDER BY trending_score DESC LIMIT 10;

-- Diferenciar a criação do repositório de sua primeira observação local.
SELECT g.model_id, g.created_at, s.first_seen
FROM gold.lancamentos g JOIN silver.models s USING (model_id)
ORDER BY g.created_at DESC LIMIT 15;
