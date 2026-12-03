# import base64
# def get_diff(s1, s2):
#    base64chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
#    res = 0
#    for i in range(len(s2)):
#        if s1[i] != s2[i]:
#            return abs(base64chars.index(s1[i]) - base64chars.index(s2[i]))
#    return res
# def b64_stego_decode():
#    file = open(r"D:\CSDN\python\base.txt", "rb")
#    x = '' # x即bin_str
#    lines = file.readlines()
#    for line in lines:
#        l = str(line, encoding="utf-8")
#        stego = l.replace('\n', '')
#        realtext = base64.b64decode(l)
#        realtext = str(base64.b64encode(realtext), encoding="utf-8")
#        diff = get_diff(stego, realtext)
#        n = stego.count('=')
#        if diff:
#            x += bin(diff)[2:].zfill(n * 2)
#        else:
#            x += '0' * n * 2
#    i = 0
#    flag = ''
#    while i < len(x):
#        if int(x[i:i+8], 2):
#            flag += chr(int(x[i:i+8], 2))
#        i += 8
#    print(flag)
# if __name__ == '__main__':
#    b64_stego_decode()
#!/usr/bin/python3
#coding=utf-8
import cv2, os
import argparse
from generate_multi_plate import MultiPlateGenerator
from flask import Flask, request
import base64
import re

app = Flask(__name__)

@app.route("/") #路由: 首页
def hello():
    return {'message': 'welcome to chinese_license_plate_generator api server!'}

@app.route('/server.php', methods=['POST', 'GET']) #路由/whatever_by_key.php, 接收方法: get, post 都行
def plate_special():
    plate_number = request.values.get('cphm')
    bg_color = request.values.get('cpys')
    double = request.values.get('double')

    if(bg_color=='0'):
        bg_color='blue'
    if(bg_color=='1'):
        bg_color='yellow'
    if(bg_color=='4'):
        bg_color='green_car'
    if(bg_color=='6'):
        bg_color='green_truck'

    if(double==None):
        double=False
    if(double=='0'):
        double=False
    if(double=='1'):
        double=True

    # 按正则表达式，判断，纠正车牌号颜色
    regex_0_1 = re.compile(r"[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼]{1}[A-Z]{1}[A-HJ-NP-Z0-9]{5}$");
    regex_4 = re.compile(r"[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼]{1}[A-Z]{1}[DABCEFGHJK]{1}[A-HJ-NP-Z0-9]{4}$");
    regex_6 = re.compile(r"[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤青藏川宁琼]{1}[A-Z]{1}[0-9]{5}[DABCEFGHJK]{1}$");

    if(regex_4.match(plate_number)!=None):
        bg_color='green_car'

    if(regex_6.match(plate_number)!=None):
        bg_color='green_truck'

    if(not(regex_0_1.match(plate_number)!=None or regex_4.match(plate_number)!=None or regex_6.match(plate_number)!=None)):
        return '<img src="号码规则无效"></img>'

    base_dir = os.path.dirname(os.path.abspath(__file__))
    generator = MultiPlateGenerator(os.path.join(base_dir, 'plate_model'),
                                    os.path.join(base_dir, 'font_model'))
    img = generator.generate_plate_special(plate_number, bg_color, double)
    image_code = str(base64.b64encode(cv2.imencode('.jpg', img)[1]))[2:-1]
    return '<img src="data:image/jpeg;base64,'+image_code+'"></img>'

@app.route('/random.php', methods=['POST', 'GET']) #路由: 随机生成车牌, count 指定数量(默认1, 最多50)
def plate_random():
    count = request.values.get('count')
    try:
        count = int(count)
    except (TypeError, ValueError):
        count = 1
    count = max(1, min(count, 50))

    base_dir = os.path.dirname(os.path.abspath(__file__))
    generator = MultiPlateGenerator(os.path.join(base_dir, 'plate_model'),
                                    os.path.join(base_dir, 'font_model'))

    parts = []
    for _ in range(count):
        img, _, plate_number, bg_color, is_double = generator.generate_plate()
        image_code = str(base64.b64encode(cv2.imencode('.jpg', img)[1]))[2:-1]
        label = '{} / {} / {}'.format(plate_number, bg_color, '双层' if is_double else '单层')
        parts.append('<div><img src="data:image/jpeg;base64,' + image_code + '"></img>'
                     '<div>' + label + '</div></div>')
    return ''.join(parts)


if __name__ == "__main__":
    app.run(host='0.0.0.0', port=10086)