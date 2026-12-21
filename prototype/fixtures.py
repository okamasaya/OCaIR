from PIL import Image,ImageDraw,ImageFont
for i,text in enumerate(['商品番号 0012','東京 ABC123','合計 980円','0123456789','注文番号 0056','']):
    font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',40)
    img=Image.new('RGB',(420,100),'white')
    ImageDraw.Draw(img).text((20,12),text,font=font,fill='black')
    path=f"case{i}.png"
    img.save(path)
