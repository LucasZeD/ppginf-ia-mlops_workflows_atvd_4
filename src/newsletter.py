"""Compor as versões HTML e texto do mesmo boletim semanal."""

from datetime import date
from html import escape

from src.analytics import INDICATORS, metric
from src.sizes import format_size, link, measure


def number(value):
    return f"{value:,}".replace(",", ".") if value is not None else "n/d"


def detail(row, indicator):
    # Explicitar o motivo da seleção sem apresentar a pontuação interna do Hub.
    parts = []
    if indicator == "lancamentos":
        parts.append("Repositório criado em " + metric(row, indicator))
    if indicator == "crescimento":
        parts.append("Alta diária de " + metric(row, indicator).replace(".", ","))
    if row["descricao"]:
        parts.append(row["descricao"][0].upper() + row["descricao"][1:])
    return ". ".join(parts) or "Consultar a ficha do modelo para conhecer os usos descritos pelo autor"


def render(start, stop, coverage, sections):
    # Reunir os dados de uma única leitura para manter o texto e o HTML equivalentes.
    first, last = date.fromisoformat(start), date.fromisoformat(stop)
    period = f"{first:%d/%m} a {last:%d/%m/%Y} (UTC)"
    count = len({row["model_id"] for _, _, rows in sections for row in rows})
    title = f"{count} {'modelo para explorar' if count == 1 else 'modelos para explorar'}"
    if not count:
        title = "Sem destaques para os filtros escolhidos"
    note = ("Considerar o maior valor observado por modelo no período e as curtidas da mesma data. "
            "O contador de downloads do Hub não equivale a downloads na semana. "
            "Tendências seguem a ordenação do Hub. Popularidade não mede qualidade. "
            "ST indica o total SafeTensors e ARQ indica um arquivo individual, às vezes só um componente. "
            "Nenhuma medida representa o consumo de VRAM. Usar n/d quando faltar informação.")
    lines = [f"ModelRadar | {period}", f"Cobertura: {coverage} de 7 dias.", title]
    content = []
    for category, indicator, rows in sections:
        section = INDICATORS[indicator]
        lines.extend(["", category.upper(), section])
        content.append(f"""
        <tr><td style="padding:22px 24px 12px;background:#e2f5f0;color:#00594f">
        <strong style="font-size:12px;letter-spacing:1.6px">{category.upper()}</strong>
        <h2 style="font-size:21px;color:#10304a;margin:5px 0">{section}</h2></td></tr>""")
        for rank, row in enumerate(rows, 1):
            name = row["model_id"]
            url = link(row)
            desc = detail(row, indicator)
            size, source = measure(row)
            label = format_size(size)
            if size:
                label += " ST" if source == "SafeTensors" else " ARQ"
            downloads, likes = number(row["downloads"]), number(row["likes"])
            day = row["reference_date"]
            lines.extend([f"{rank}. {name} | {day}", desc, url,
                          f"{downloads} downloads | {likes} curtidas | {label}"])
            # Escapar os dados de origem e manter o link sob o domínio do Hub.
            content.append(f"""
            <tr><td style="padding:18px 24px;border-bottom:1px solid #dae4eb;overflow-wrap:anywhere">
            <span style="color:#00766b;font-size:14px"><b>{rank:02d}</b></span>&nbsp;
            <a href="{escape(url)}" style="font-size:18px;font-weight:bold;color:#12395c">{escape(name)}</a>
            <p style="font-size:14px;color:#40556b;line-height:1.45;margin:7px 0 12px">{escape(desc)}.</p>
            <table role="presentation" width="100%" style="font-size:15px;color:#10304a">
            <tr><td width="37%"><b>{downloads}</b><br><small>Downloads</small></td>
            <td width="29%"><b>{likes}</b><br><small>Curtidas</small></td>
            <td><b>{label}</b><br><small>Tamanho</small></td></tr></table>
            <p style="margin:12px 0 0;font-size:12px;color:#546878">Dados de {day} &nbsp; · &nbsp;
            <a style="color:#00695e;font-weight:bold" href="{escape(url)}">Ver no Hugging Face &#8599;</a></p>
            </td></tr>""")
    lines.extend(["", note])
    html = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>ModelRadar | {period}</title></head>
<body style="margin:0;background:#edf3f6;font-family:Arial,sans-serif;color:#122f49">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"><tr><td align="center">
<table role="presentation" width="100%" cellspacing="0" cellpadding="0"
 style="max-width:640px;text-align:left;background:#fff;font-family:Arial,sans-serif">
<tr><td style="padding:24px;background:#10304a;color:white;border-top:5px solid #21bc9f">
<b style="font-size:19px">Model<span style="color:#70ead1">Radar</span></b>
<span style="color:#a8d8e2;font-size:12px;letter-spacing:1px">&nbsp; / &nbsp; SEMANA {last:%V}</span>
<h1 style="margin:20px 0 10px;font-size:28px">{title}</h1>
<span style="font-size:14px;color:#e4f1fb">{period} &nbsp; · &nbsp; Cobertura de {coverage} de 7 dias</span>
</td></tr>
{''.join(content)}
<tr><td style="padding:22px 24px;background:#f6f9fb;font-size:13px;line-height:1.55;color:#415970">
<b>Como ler os dados</b><br>{note}
<br><br><b>Quer mudar o próximo boletim?</b><br>Peça ao assistente do ModelRadar para ajustar os temas e o número de destaques.</td></tr>
</table></td></tr></table></body></html>"""
    return "\n".join(lines), html
