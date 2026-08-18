"""
AI_FingerPrint_UUID: 20260430-SU4Iajs4
"""
import os
import shutil

def create_folder_and_copy_files(folder_name,files_to_copy, remove = True):
    # 检查文件夹是否已存在，如果不存在则创建
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)
        print(f"文件夹 '{folder_name}' 创建成功！")
    else:
        print(f"文件夹 '{folder_name}' 已存在。")
    
    # 2. 指定要复制的文件

    
    # 3. 复制文件到目标文件夹
    for file in files_to_copy:
        if os.path.exists(file):
            #destination = os.path.join(folder_name, file)
            shutil.copy2(file, folder_name)  # copy2保留文件的元数据
            
            print(f"文件 '{file}' 已复制到 '{folder_name}'")
            if ".json" not in file and remove:
                os.remove(file)
                print(f"文件 '{file}' 已成功删除！")
        else:
            print(f"文件 '{file}' 不存在，跳过复制。")
