"""Package checked PNGs with plain-text explanations into an offline study page."""
import argparse
from base64 import b64encode
from html import escape
from io import BytesIO
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


STYLE = """
*{box-sizing:border-box}body{margin:0 auto;padding:30px 5% 80px;max-width:1060px;
font:17px/1.8 system-ui,"Microsoft YaHei",sans-serif;color:#172828;background:#fff}
h1,h2,h3{line-height:1.45;margin:0 0 12px}h1{font-size:26px}h2{font-size:23px}h3{font-size:19px}
nav{display:flex;gap:16px;flex-wrap:wrap;font-size:15px}a,summary,b{color:#086954}
article{padding:32px 0 18px}article+article{border-top:1px solid #cbded9;margin-top:26px}
p{margin:.55em 0 1em;max-width:44em}small{color:#526a65}header{margin-bottom:18px}
input{position:absolute;opacity:0}label{display:inline-block;cursor:pointer;font-size:15px;
padding:5px 16px;border-bottom:2px solid #dce5e2;color:#516763}
input:focus-visible+label{outline:2px solid #087862}
input:checked+label{color:#086954;border-color:#087862;font-weight:650}
figure{margin:12px 0}img{display:block;margin:auto;max-width:100%;height:auto}
button{cursor:zoom-in;background:none;border:0;padding:0;width:100%;display:block}
section{padding-top:23px;break-inside:avoid}section+section{margin-top:22px;border-top:1px solid #e2eae7}
section b{margin-right:12px;font-size:16px;font-variant-numeric:tabular-nums}
.overview{display:none}.all:checked~.overview{display:block}.all:checked~.steps{display:none}
details{margin-top:26px;padding:14px 0;border-block:1px solid #cadcd7}summary{cursor:pointer;font-weight:600}
dialog{padding:0;border:0;max-width:96vw;max-height:94vh;overflow:auto}
dialog::backdrop{background:#11252199}dialog img{max-width:none}
dialog form{position:sticky;top:0;left:0;display:flex;justify-content:space-between;align-items:center;padding:8px 16px;background:white}
dialog button{width:auto;cursor:pointer;font-size:16px;color:#086954}
@media(max-width:560px){body{font-size:16px;padding:20px 16px 55px}h1{font-size:23px}h2{font-size:21px}h3{font-size:17px}}
@media print{body{font-size:11pt;padding:0}nav,input,label,dialog,details{display:none}
article .steps{display:block!important}article .overview{display:none!important}article+article{break-before:page}img{max-height:52mm}}
"""
VIEWER = """
<dialog><form method="dialog"><a download="reaction.png">保存 PNG</a><button>关闭</button></form><img alt=""></dialog>
<script>
const dialog=document.querySelector('dialog'),large=dialog.querySelector('img');
document.querySelectorAll('figure button').forEach(btn=>btn.onclick=()=>{
 const im=btn.querySelector('img');
 large.src=im.src;large.alt=im.alt;dialog.querySelector('a').href=im.src;
 dialog.querySelector('a').download=im.alt+'.png';
 dialog.showModal();dialog.scrollTo(0,0);
});
</script>"""


def text(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Supply nonempty plain text for each required field')
    return escape(value.strip())


def paragraphs(value):
    return ''.join('<p>'+text(s)+'</p>' for s in text_lines(value))


def text_lines(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError('An explanation is required after each figure')
    return [s for s in value.splitlines() if s.strip()]


def load_png(folder, name):
    path = (folder / name).resolve()
    if not path.is_relative_to(folder.resolve()) or path.suffix.lower() != '.png':
        raise ValueError('Use local PNGs in the input directory or its subdirectories')
    with Image.open(path, formats=['PNG']) as im:
        result = Image.new('RGB', im.size, 'white')
        layer = im.convert('RGBA')
        result.paste(layer, mask=layer.getchannel('A'))
        return result


def overview(images):
    """Show every supplied step exactly once, numbered in reading order."""
    cols = 2 if len(images) >= 4 else 1
    width = min(1500, max(i.width for i in images))
    rows = []
    for start in range(0, len(images), cols):
        row = []
        for im in images[start:start+cols]:
            item = im.copy()
            item.thumbnail((width-70, int(width*.60)), Image.Resampling.LANCZOS)
            row.append(item)
        rows.append((row, max(i.height for i in row)+64))
    page = Image.new('RGB', (cols*width, sum(h for _, h in rows)), 'white')
    pen = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=max(16, width//35))
    y = 0
    for r, (row, h) in enumerate(rows):
        for c, item in enumerate(row):
            x = c*width
            pen.text((x+10, y+4), f'{r*cols+c+1:02}', fill='#087862', font=font)
            page.paste(item, (x+(width-item.width)//2, y+(h-item.height)//2+12))
        y += h
        if y < page.height:
            pen.line((10,y-1,page.width-10,y-1),fill='#d5e3df',width=2)
    return page


def figure(image, title, width=680):
    data = BytesIO()
    image.save(data, format='PNG')
    encoded = b64encode(data.getvalue()).decode('ascii')
    return (f'<figure><button type="button" aria-label="放大 · {title}">'
            f'<img width="{min(image.width,width)}" alt="{title}" src="data:image/png;base64,{encoded}">'
            '</button></figure>')


def build(data, folder, output):
    title = text(data['title'])
    lessons = data['lessons']
    if not isinstance(lessons, list) or not lessons:
        raise ValueError('Supply one or more lessons')
    nav = ''.join(f'<a href="#q{i}">{text(l["title"])}</a>' for i,l in enumerate(lessons,1))
    html = ['<!doctype html><html lang="zh-CN"><meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width,initial-scale=1">',
            f'<title>{title}</title><style>{STYLE}</style><body><h1>{title}</h1>',
            f'<nav>{nav}</nav>' if len(lessons)>1 else '']
    output.parent.mkdir(exist_ok=True,parents=True)
    for i, lesson in enumerate(lessons,1):
        steps = lesson['steps']
        if not isinstance(steps, list) or not 1 <= len(steps) <= 20:
            raise ValueError('Supply 1 to 20 checked steps')
        images = [load_png(folder,s['png']) for s in steps]
        sheet = overview(images)
        sheet.save(output.with_name(f'{output.stem}-overview-{i}.png'))
        html.append(f'<article id="q{i}"><header><small>{escape(lesson.get("source",""))}</small>'
                    f'<h2>{text(lesson["title"])}</h2>{paragraphs(lesson["intro"])}</header>')
        if lesson.get('net'):
            net = lesson['net']
            html.append(figure(load_png(folder,net['png']), text(net['title']))+paragraphs(net['why']))
        html.append(f'<input type="radio" id="s{i}" name="mode{i}" checked><label for="s{i}">分步讲解</label>'
                    f'<input type="radio" id="a{i}" class="all" name="mode{i}"><label for="a{i}">完整图</label>'
                    '<div class="overview">'+figure(sheet,text(lesson['title']),990)+
                    paragraphs(lesson['summary'])+'</div><div class="steps">')
        for n,(step,image) in enumerate(zip(steps,images),1):
            caption = text(step['title'])
            html.append(f'<section><h3><b>{n:02}</b>{caption}</h3>'+figure(image,caption)+
                        paragraphs(step['why']))
            if step.get('detail'):
                detail = step['detail']
                html.append(figure(load_png(folder,detail['png']),text(detail['title']))+
                            paragraphs(detail['why']))
            html.append('</section>')
        html.append('</div>')
        if lesson.get('quiz'):
            q = lesson['quiz']
            html.append('<details><summary>自测　'+text(q['question'])+'</summary>'+
                        paragraphs(q['answer'])+'</details>')
        html.append('</article>')
    output.write_text(''.join(html)+VIEWER+'</body></html>',encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    try:
        if args.output.suffix.lower() != '.html':
            raise ValueError('Output must be an HTML file')
        build(json.loads(args.input.read_text(encoding='utf-8-sig')),args.input.parent,args.output)
    except (ValueError,KeyError,TypeError,OSError) as exc:
        parser.error(str(exc))
