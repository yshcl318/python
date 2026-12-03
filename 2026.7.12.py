# 保存为 precise_fix.py
import os

def precise_fix_png(file_path):
    with open(file_path, 'rb') as f:
        data = f.read()
    
    # 1. 查找PNG头
    png_header = b'\x89PNG\r\n\x1a\n'
    if data[:8] != png_header:
        print("❌ 文件头不是PNG格式")
        return
    
    print("✓ PNG头验证通过")
    
    # 2. 查找IEND（在文件末尾附近）
    iend = b'\x49\x45\x4E\x44\xAE\x42\x60\x82'
    iend_pos = data.rfind(iend)  # 从后往前找
    
    if iend_pos == -1:
        print("❌ 未找到IEND")
        return
    
    print(f"✓ 找到IEND在: {hex(iend_pos)}")
    
    # 3. 查找ZIP头
    zip_header = b'\x50\x4B\x01\x02'
    zip_pos = data.find(zip_header)
    
    if zip_pos == -1:
        print("❌ 未找到ZIP头，尝试提取到IEND")
        png_data = data[:iend_pos + 8]
    else:
        print(f"✓ 找到ZIP头在: {hex(zip_pos)}")
        
        # 如果ZIP在IEND之前，提取PNG数据到ZIP之前，然后添加IEND
        if zip_pos < iend_pos:
            # 提取ZIP之前的PNG数据
            png_data = data[:zip_pos]
            # 添加标准的IEND块
            iend_block = b'\x00\x00\x00\x00IEND\xae\x42\x60\x82'
            png_data = png_data + iend_block
            print("✓ 使用标准IEND块（因为原IEND在ZIP之后）")
        else:
            # ZIP在IEND之后，直接提取到IEND
            png_data = data[:iend_pos + 8]
    
    # 验证PNG数据
    if png_data[:8] != png_header:
        print("❌ 修复后的数据PNG头无效")
        return
    
    if not png_data.endswith(b'\x49\x45\x4E\x44\xAE\x42\x60\x82'):
        print("⚠️ 警告: 修复后的数据不以IEND结尾")
        # 强制添加IEND
        if not png_data.endswith(b'IEND'):
            png_data = png_data + b'\x00\x00\x00\x00IEND\xae\x42\x60\x82'
            print("✓ 强制添加IEND")
    
    # 保存
    output_path = os.path.splitext(file_path)[0] + '_fixed2.png'
    with open(output_path, 'wb') as f:
        f.write(png_data)
    
    print(f"\n✅ 修复完成！")
    print(f"   文件: {output_path}")
    print(f"   大小: {len(png_data)} 字节")
    
    # 尝试提取ZIP
    if zip_pos != -1 and zip_pos < iend_pos:
        zip_data = data[zip_pos:iend_pos]
        if zip_data.startswith(b'PK'):
            zip_path = os.path.splitext(file_path)[0] + '_extracted.zip'
            with open(zip_path, 'wb') as f:
                f.write(zip_data)
            print(f"   ZIP已提取: {zip_path} ({len(zip_data)} 字节)")

if __name__ == '__main__':
    precise_fix_png(r'D:\新建文件夹\IDAT.png')