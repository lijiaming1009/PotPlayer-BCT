import logging
from xml.etree import ElementTree as ET
from collections import namedtuple

# 定义一个具名元组来存储弹幕信息
Danmaku = namedtuple('Danmaku', ['time', 'mode', 'size', 'color', 'text'])

def parse_bilibili_xml(file_path):
    """
    解析 Bilibili 格式的 XML 弹幕文件

    :param file_path: XML 文件路径
    :return: 一个包含 Danmaku 对象的列表
    """
    danmaku_list = []
    try:
        tree = ET.parse(file_path)
        root = tree.getroot()
        for d_element in root.findall('d'):
            try:
                p_attrib = d_element.get('p').split(',')
                danmaku = Danmaku(
                    time=float(p_attrib[0]),
                    mode=int(p_attrib[1]),
                    size=int(p_attrib[2]),
                    color=int(p_attrib[3]),
                    text=d_element.text or ''
                )
                danmaku_list.append(danmaku)
            except (IndexError, ValueError, TypeError) as e:
                logging.warning(f"解析单条弹幕失败: p='{d_element.get('p')}', text='{d_element.text}' - {e}")
                continue
    except ET.ParseError as e:
        logging.error(f"解析 XML 文件失败: {file_path} - {e}")
    except FileNotFoundError:
        logging.error(f"弹幕文件未找到: {file_path}")
    except Exception as e:
        logging.error(f"解析弹幕文件时发生未知错误: {file_path} - {e}")
    
    # 按时间排序
    danmaku_list.sort(key=lambda x: x.time)
    return danmaku_list

if __name__ == '__main__':
    # 创建一个假的 test.xml 用于测试
    xml_content = """
<i>
    <chatserver>chat.bilibili.com</chatserver>
    <chatid>123456</chatid>
    <mission>0</mission>
    <maxlimit>1000</maxlimit>
    <d p="2.5,1,25,16777215,16702208,0,f9df24b,123456789">这是第一条弹幕</d>
    <d p="5.0,1,25,16711680,16702208,0,f9df24c,987654321">这是第二条弹幕</d>
</i>
"""
    with open('../test.xml', 'w', encoding='utf-8') as f:
        f.write(xml_content)

    danmakus = parse_bilibili_xml('../test.xml')
    for dm in danmakus:
        print(dm)
    