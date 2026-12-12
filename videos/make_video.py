import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

BASE = "/tmp/claude-0/s/557956319756/scratchpad"
IMG = f"{BASE}/video/img"
OUT = f"{BASE}/video/build"
os.makedirs(OUT, exist_ok=True)
VOICE = f"{BASE}/voice/pt-br-edresson-low.onnx"

W, H = 1920, 1080
BG = (18, 24, 38)
ACCENT = (242, 169, 59)
FG = (240, 240, 240)
MUTED = (165, 175, 195)
F = "/usr/share/fonts/truetype/dejavu/"
f_title = ImageFont.truetype(F + "DejaVuSans-Bold.ttf", 64)
f_sec = ImageFont.truetype(F + "DejaVuSans-Bold.ttf", 30)
f_body = ImageFont.truetype(F + "DejaVuSans.ttf", 38)
f_big = ImageFont.truetype(F + "DejaVuSans-Bold.ttf", 62)

# Each slide: section, title, bullets, image (optional), narration
S = [
 dict(sec="", title="Manual de Montagem\ndo Sistema de Som", bullets=[
   "Mesa Behringer X Air XR18", "Processador dbx DriveRack VENU360",
   "Amplificador de fones Lexsen LHA8000 (retorno)", "2 caixas ativas RCF 912 (PA)"],
   img="i-000.png", cover=True,
   say="Olá! Neste vídeo, vamos aprender a montar o sistema de som da capela. "
       "O sistema tem uma mesa digital Behringer X R dezoito, um processador D B X DriveRack, "
       "um amplificador de fones Lexsen para o retorno dos músicos, e duas caixas ativas R C F."),
 dict(sec="Resumo rápido", title="A regra principal", bullets=[
   "Rack (XR18, DBX, LHA8000) → tomada 110 V",
   "2 caixas RCF 912 → tomada 220 V",
   "Caixas são ligadas por último", "Volume das caixas em 50%"],
   img="i-001.png",
   say="Primeiro, a regra mais importante. O rack, com a mesa, o processador e o amplificador de fones, "
       "liga na tomada de cento e dez volts. As duas caixas ligam na tomada de duzentos e vinte volts. "
       "E as caixas são sempre ligadas por último, com o volume em cinquenta por cento."),
 dict(sec="Resumo rápido", title="Montagem em 8 passos", bullets=[
   "1. Ligue o rack no 110 V e deixe ligado", "2. Tire os cabos da bag de cada caixa",
   "3. Caixa direita perto do Santíssimo; esquerda do outro lado",
   "4. Caixa esquerda → canal 1 do DBX", "5. Caixa direita → canal 2 do DBX",
   "6. Energia das caixas no 220 V", "7. Ligue a caixa direita, depois a esquerda",
   "8. Volume das duas caixas em 50%"], img=None,
   say="Em resumo, são oito passos. Ligue o rack na tomada de cento e dez volts e deixe ligado. "
       "Retire da bag de cada caixa os cabos de energia e de áudio. "
       "Posicione a caixa da direita perto do Santíssimo, e a da esquerda do outro lado. "
       "Ligue a caixa da esquerda no canal um do D B X, e a da direita no canal dois. "
       "Ligue a energia das caixas no duzentos e vinte. "
       "Depois, ligue a caixa da direita e em seguida a da esquerda. "
       "Por fim, aumente o volume das duas para cinquenta por cento."),
 dict(sec="1. Visão geral", title="Os equipamentos", bullets=[
   "XR18: mesa sem controles físicos, operada pelo app X Air Edit",
   "DriveRack VENU360: EQ, supressor de microfonia, delay e limitador",
   "LHA8000: 8 canais de fone para o retorno dos músicos",
   "RCF 912: caixas de PA, esquerda (L) e direita (R)"],
   img="i-002.png", caption="Rack: DBX no topo, LHA8000 no meio, XR18 embaixo",
   say="Vamos conhecer os equipamentos. No rack, de cima para baixo: o D B X DriveRack, que cuida da equalização, "
       "do supressor de microfonia e do limitador. No meio, o amplificador de fones L H A oito mil, "
       "com oito canais para o retorno dos músicos. E embaixo, a mesa X R dezoito, "
       "que não tem botões físicos e é controlada pelo aplicativo X Air Edit."),
 dict(sec="1. Visão geral", title="Caminho do sinal", bullets=[
   "PA: microfones e instrumentos → XR18 → Main L/R → DriveRack → caixas RCF L e R",
   "Retorno: XR18 → saídas Aux → entradas do LHA8000 → fones dos músicos"], img=None,
   say="O som segue dois caminhos. Para o público, os microfones e instrumentos entram na mesa, "
       "saem pelo Main esquerdo e direito, passam pelo DriveRack e chegam às caixas. "
       "Para o retorno, a mesa envia as saídas auxiliares para o L H A oito mil, que alimenta os fones dos músicos."),
 dict(sec="2. Antes de sair", title="Lista de verificação", bullets=[
   "Rack + cabo de energia (110 V)", "2 caixas RCF 912 nas bags, com cabos",
   "Régua 110 V (rack) e extensão 220 V (caixas)", "2 tripés para as caixas",
   "Cabos XLR e P10", "Fones, um por músico", "Roteador Wi-Fi e cabo de rede",
   "Tablet com o X Air Edit", "Fita crepe e caneta"], img=None,
   say="Antes de sair, confira a lista. O rack com o cabo de energia. As duas caixas nas bags, com seus cabos. "
       "Régua de cento e dez e extensão de duzentos e vinte. Dois tripés. Cabos X L R e P dez. "
       "Um fone por músico. Roteador e cabo de rede. O tablet com o aplicativo. E fita crepe com caneta para identificar os cabos."),
 dict(sec="3. Cenas salvas", title="Cenas da capela no XR18", bullets=[
   "Grupo de oração → reunião do grupo de oração", "Vésperas → celebração das Vésperas",
   "X Air Edit → menu Scenes → escolha a cena → confirme",
   "Antes de carregar: volume das caixas baixo!",
   "Senhas e acessos: consulte o manual impresso"], img=None,
   say="A mesa já tem duas cenas salvas: Grupo de oração e Vésperas. "
       "Para carregar, abra o X Air Edit, entre no menu Scenes, escolha a cena e confirme. "
       "Atenção: antes de carregar uma cena, confirme que o volume das caixas está baixo. "
       "As senhas de acesso estão no manual, e não devem ser compartilhadas."),
 dict(sec="4. Escolha do local", title="Onde posicionar", bullets=[
   "Caixas À FRENTE da linha dos microfones", "Em ângulo para o público, 2 a 3 m entre elas",
   "Na altura da cabeça do público sentado, em tripé",
   "Rack em local seguro, longe da passagem",
   "Energia separada dos cabos de áudio"], img="i-000.png",
   say="Agora, o local. As caixas ficam sempre à frente da linha dos microfones, nunca atrás. Isso reduz a microfonia. "
       "Abra as caixas em ângulo para o público, com dois a três metros entre elas, na altura da cabeça de quem está sentado. "
       "Deixe o rack em local seguro, longe da passagem de pessoas, e mantenha os cabos de energia separados dos cabos de áudio, para evitar ruído."),
 dict(sec="5. Montagem", title="Regra de ouro", bullets=[
   "Faça todas as ligações com TUDO DESLIGADO", "e com o volume das caixas no mínimo"],
   img=None, big=True,
   say="Antes de começar a montagem, a regra de ouro: faça todas as ligações com tudo desligado, e com o volume das caixas no mínimo."),
 dict(sec="5. Montagem", title="Passos 1 e 2: rack e energia", bullets=[
   "Rack em superfície firme e nivelada", "Tampa frontal fora, sem tapar a ventilação",
   "Rack no 110 V, de preferência em régua com terra",
   "O XR18 leva cerca de 1 minuto para ligar",
   "Caixas: só 220 V, NUNCA 110 V", "Caixas desligadas até o passo 4"],
   img="i-002.png",
   say="Passo um: apoie o rack em superfície firme, retire a tampa frontal sem tapar a ventilação, e confira se os equipamentos estão firmes. "
       "Passo dois: ligue o rack no cento e dez, de preferência numa régua com fio terra. A mesa leva cerca de um minuto para iniciar. "
       "As caixas usam somente duzentos e vinte volts, nunca cento e dez. E elas ficam desligadas até o passo quatro."),
 dict(sec="5. Montagem", title="Passo 3: microfones e instrumentos", bullets=[
   "Microfones começam na entrada 9", "Entradas 1 a 16: combo XLR/P10",
   "17 e 18: entradas de linha P10", "Identifique cada cabo com fita",
   "Anote o canal de cada fonte"], img="i-003.png",
   caption="Caixa de conexão com os canais numerados",
   say="Passo três: microfones e instrumentos. Na mesa, os microfones começam a partir da entrada nove. "
       "O primeiro microfone vai na nove, o segundo na dez, e assim por diante. "
       "Use a caixa de conexão numerada, identifique cada cabo com fita, e anote o canal de cada fonte."),
 dict(sec="5. Montagem", title="Canais na mesa", bullets=[
   "1–2: Violão 1 e Violão 2", "3–4: Teclado esquerdo e direito", "5: Baixo",
   "6–7: Cajón (kick e overhead)", "8: livre", "9–14: Vozes V1 a V6",
   "15: Pregador", "16: Sem fio do cantor"], img="i-004.png",
   caption="Tela do X Air Edit",
   say="Esta é a sequência dos canais na mesa. Um e dois, os violões. Três e quatro, o teclado. Cinco, o baixo. "
       "Seis e sete, o cajón. O oito fica livre. Do nove ao catorze, as vozes. "
       "O quinze é o microfone do pregador, e o dezesseis, o microfone sem fio do cantor."),
 dict(sec="5. Montagem", title="Passo 4: ligar a mesa à PA", bullets=[
   "Pegue os cabos de áudio na bag de cada caixa",
   "Caixa direita (perto do Santíssimo) → canal 2 do DBX",
   "Caixa esquerda → canal 1 do DBX",
   "Main L e Main R do XR18 → entradas do DBX",
   "Ligue a direita, depois a esquerda; volume 50%"], img="i-001.png",
   say="Passo quatro: ligar a mesa às caixas. A caixa da direita, perto do Santíssimo, vai no canal dois do D B X. "
       "A da esquerda, no canal um. Confirme que as saídas Main da mesa estão ligadas nas entradas do D B X. "
       "Então ligue a caixa da direita, depois a da esquerda, e coloque o volume das duas em cinquenta por cento."),
 dict(sec="5. Montagem", title="Passos 5 e 6: retorno e Wi-Fi", bullets=[
   "Cada saída Aux do XR18 = um mix de fone", "Aux → entrada (1 a 8) do LHA8000, cabo P10",
   "Fone de cada músico na saída frontal", "Potenciômetros do LHA8000 no mínimo",
   "Wi-Fi: roteador na porta ETHERNET do XR18 (recomendado)",
   "Abra o X Air Edit → escolha a mesa → Connect"], img=None,
   say="Passo cinco: o retorno. Cada saída auxiliar da mesa é um mix independente. Ligue cada uma numa entrada do L H A oito mil, "
       "conecte os fones na frente do aparelho, e deixe os volumes no mínimo. "
       "Passo seis: a conexão. A forma recomendada é ligar o roteador na porta ethernet da mesa e conectar o tablet ao roteador. "
       "Depois, abra o X Air Edit, escolha a mesa e toque em Connect."),
 dict(sec="6. Ligar e desligar", title="Sempre nesta ordem", bullets=[
   "LIGAR: XR18 → DriveRack → LHA8000 → Caixas",
   "DESLIGAR: Caixas → LHA8000 → DriveRack → XR18",
   "Isso evita estouros que danificam as caixas"], img=None, big=True,
   say="A ordem para ligar é sempre: mesa, DriveRack, amplificador de fones e, por último, as caixas. "
       "Para desligar, faça o contrário: caixas primeiro, e a mesa por último. Isso evita estouros que podem danificar as caixas."),
 dict(sec="6. Ligar e desligar", title="Arrumação dos microfones", bullets=[
   "Monte como na foto", "Tripés alinhados", "Cabos organizados", "Nada solto à vista"],
   img="i-005.png",
   say="A arrumação também importa. Monte os microfones e instrumentos como na foto, com os tripés alinhados, "
       "os cabos organizados e nada solto à vista."),
 dict(sec="7. Ajustes iniciais", title="Mesa e DriveRack", bullets=[
   "Main em 0 dB, canais embaixo", "Gain: picos entre −18 e −6 dB, sem vermelho",
   "Low Cut nas vozes (80 a 100 Hz)", "DriveRack: entrada sem clip",
   "Saídas fullrange, AFS ligado, limitador ativo",
   "Caixas em 50%, nível igual nas duas"], img=None,
   say="Ajustes iniciais. Na mesa, coloque o Main em zero d B e os canais embaixo. Peça para cada pessoa falar ou tocar, "
       "e ajuste o ganho até os picos ficarem entre menos dezoito e menos seis d B, sem acender o vermelho. "
       "Ative o filtro Low Cut nos microfones de voz. No DriveRack, confirme que a entrada não está saturando, "
       "deixe as saídas em fullrange, ative o supressor de microfonia e o limitador. As caixas ficam em cinquenta por cento, no mesmo nível."),
 dict(sec="7. Ajustes iniciais", title="Retorno (fones)", bullets=[
   "Numeração da esquerda para a direita", "Fone nº 1 = primeiro microfone a partir dos bancos",
   "Monte o mix de cada Aux no menu Sends", "Suba o volume devagar, com o músico",
   "Evite volume alto: proteja a audição"], img=None,
   say="No retorno, a numeração é sempre da esquerda para a direita. O fone número um é o primeiro microfone, "
       "contando a partir dos bancos em direção ao altar. Monte o mix de cada auxiliar no menu Sends, "
       "suba o volume devagar junto com o músico, e evite volume alto para proteger a audição."),
 dict(sec="8. Passagem de som", title="Soundcheck", bullets=[
   "Um canal por vez, começando pela voz principal",
   "Suba até começar a microfonia, depois baixe 3 a 6 dB",
   "EQ para tirar microfonia ou som embolado", "Teste todos juntos",
   "Caminhe pelo público", "Salve uma cena (menu Scenes)"], img=None,
   say="Na passagem de som, teste um canal por vez, começando pela voz principal. Suba o volume até começar a microfonia, "
       "e depois baixe de três a seis d B para ter margem. Ajuste a equalização, teste todos juntos, "
       "caminhe pelo público para ouvir o som em vários pontos, e no final salve uma cena."),
 dict(sec="9. Desmontagem", title="Desmontagem", bullets=[
   "Zere os volumes: Main, LHA8000 e caixas",
   "Desligue: caixas → LHA8000 → DriveRack → XR18",
   "Retire energia, depois áudio", "Enrole os cabos em over-under",
   "Caixas protegidas, rack travado", "Confira a lista de verificação"], img=None,
   say="Para desmontar, zere todos os volumes. Desligue na ordem: caixas, amplificador de fones, DriveRack e mesa. "
       "Retire os cabos de energia e depois os de áudio. Enrole os cabos no padrão over-under, alternando o sentido da volta. "
       "Guarde as caixas protegidas, trave o rack, e confira os itens com a lista de verificação."),
 dict(sec="10. Solução de problemas", title="Problemas comuns", bullets=[
   "Sem som: cabos, Main, preset do DBX, ganho das caixas",
   "Som de um lado só: troque o cabo, confira Main L/R",
   "Zumbido: separe cabos, régua com terra",
   "Microfonia: reposicione caixas, AFS, EQ",
   "App não conecta: rede Wi-Fi certa, roteador perto",
   "Distorção: reduza o Gain", "Estouro ao ligar: caixas por último"], img=None,
   say="Alguns problemas comuns. Sem som: confira os cabos, a saída Main, o preset do DriveRack e o ganho das caixas. "
       "Som de um lado só: troque o cabo. Zumbido: separe os cabos de energia e use régua com terra. "
       "Microfonia: reposicione as caixas e use o supressor. Aplicativo não conecta: confira a rede Wi-Fi. "
       "Distorção: reduza o ganho do canal. E estouro ao ligar: as caixas devem ser ligadas por último."),
 dict(sec="11. Cuidados", title="Cuidados importantes", bullets=[
   "Nunca mexa em cabos com caixas ligadas e volume alto",
   "Não cubra a ventilação", "Proteja de chuva, umidade e calor",
   "Não atualize o firmware pouco antes de um evento",
   "Faça backup da cena e do preset", "Volume moderado nos fones"], img=None,
   say="Cuidados importantes. Nunca ligue ou desligue cabos com as caixas ligadas e volume alto. Não cubra a ventilação. "
       "Proteja o equipamento de chuva e calor. Não atualize a mesa pouco antes de um evento. "
       "Faça backup das cenas e do preset. E mantenha o volume moderado, principalmente nos fones."),
 dict(sec="12. Guarda", title="Guarda na sacristia", bullets=[
   "Caixas nas bags, em pé, ao lado do arquivo (com os cabos)",
   "Rack fechado e travado, ao lado das bags",
   "Microfones sem fio na caixa original, sobre o rack",
   "Cesto bege por cima", "Confira a lista de verificação"],
   img="i-006.png",
   say="Por fim, guarde tudo na sacristia, como na foto. As caixas nas bags, em pé, ao lado do arquivo, com os cabos dentro. "
       "O rack fechado e travado, ao lado das bags. Os microfones sem fio na caixa original, sobre o rack, e o cesto bege por cima. "
       "Confira se nada ficou de fora. Obrigado, e bom trabalho!"),
]


def wrap(draw, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines


def render(i, s):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 10], fill=ACCENT)
    has_img = s.get("img") is not None
    text_w = 860 if has_img else 1700
    x, y = 110, 90
    if s["sec"]:
        d.text((x, y), s["sec"].upper(), font=f_sec, fill=ACCENT); y += 60
    for line in s["title"].split("\n"):
        d.text((x, y), line, font=f_title, fill=FG); y += 82
    y += 40
    if has_img:
        ph = Image.open(f"{IMG}/{s['img']}").convert("RGB")
        maxw, maxh = 820, 760
        r = min(maxw / ph.width, maxh / ph.height)
        ph = ph.resize((int(ph.width * r), int(ph.height * r)), Image.LANCZOS)
        px = 1000 + (maxw - ph.width) // 2
        py = (H - ph.height) // 2 - (20 if s.get("caption") else 0)
        d.rounded_rectangle([px - 6, py - 6, px + ph.width + 6, py + ph.height + 6], 14, fill=(50, 60, 82))
        im.paste(ph, (px, py))
        if s.get("caption"):
            for k, cl in enumerate(wrap(d, s["caption"], f_sec, maxw)):
                d.text((1000, py + ph.height + 24 + k * 38), cl, font=f_sec, fill=MUTED)
    font = f_big if s.get("big") else f_body
    lh = 1.35
    for b in s["bullets"]:
        lines = wrap(d, b, font, text_w - 50)
        if not s.get("big") and not s.get("cover"):
            d.ellipse([x, y + 14, x + 16, y + 30], fill=ACCENT)
        for k, ln in enumerate(lines):
            d.text((x + (0 if s.get("big") or s.get("cover") else 40), y), ln, font=font,
                   fill=FG if not s.get("cover") else MUTED)
            y += int(font.size * lh)
        y += 14 if not s.get("big") else 30
    d.text((W - 160, H - 60), f"{i + 1}/{len(S)}", font=f_sec, fill=MUTED)
    im.save(f"{OUT}/s{i:02d}.png")


parts = []
for i, s in enumerate(S):
    render(i, s)
    wav = f"{OUT}/s{i:02d}.wav"
    subprocess.run([sys.executable, "-m", "piper", "-m", VOICE, "-f", wav, "--length-scale", "1.05",
                    "--sentence-silence", "0.35"],
                   input=s["say"].encode(), check=True, stderr=subprocess.DEVNULL)
    mp4 = f"{OUT}/s{i:02d}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", f"{OUT}/s{i:02d}.png",
                    "-i", wav, "-af", "apad=pad_dur=1.0,adelay=500|500", "-shortest",
                    "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-r", "25",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "44100", mp4], check=True)
    parts.append(mp4)
    print("slide", i + 1, "ok", flush=True)

with open(f"{OUT}/list.txt", "w") as fh:
    fh.writelines(f"file '{p}'\n" for p in parts)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/list.txt",
                "-c", "copy", "-movflags", "+faststart", sys.argv[1]], check=True)
print("done")
