#!/bin/bash

# 批量创建htpasswd用户脚本
# 密码统一设置为: password
# 用户名格式: 拼音首字母+工号

PASSWORD_FILE="/passwords"
DEFAULT_PASSWORD="password"

# 用户列表（姓名、拼音、工号）
# 用户名格式：全拼+工号（如 zhuchaopeng02520）
USERS=(
    "朱超鹏 zhuchaopeng 02520"
    "左悦 zuoyue 04357"
    "王克峰 wangkefeng 05308"
    "王炜男 wangweinan 11619"
    "张明阳 zhangmingyang 13077"
    "杨宇蓝 yangyulan 14345"
    "金广岗 jinguanggang 17351"
    "赵维超 zhaoweichao 17638"
    "岳永霞 yueyongxia 18355"
    "刘浩 liuhao 22055"
    "闫振兴 yanzhenxing 22415"
    "张晨光 zhangchenguang 22588"
    "张运豪 zhangyunhao 23671"
    "王彦秀 wangyanxiu 24499"
    "王衣雪 wangyixue 26777"
    "吉怀斌 jihuaibin 31397"
    "王智鹏 wangzhipeng 32393"
    "王孟明 wangmengming 33043"
    "杜宇晗 duyuhan 33263"
    "钟海娜 zhonghaina 06454"
    "顾斌 gubin 07730"
    "蔡雨晨 caiyuchen 19280"
    "胡栋 hudong 24275"
    "林长望 linchangwang 04414"
    "徐婧 xujing 03216"
    "郭英军 guoyingjun 04036"
    "刘月娟 liuyuejuan 11711"
    "王梦龙 wangmenglong 12135"
    "刘德继 liudeji 12174"
    "杜战战 duzhanzhan 13008"
    "王玉兵 wangyubing 22039"
    "张文斌 zhangwenbin 22433"
    "孙婷婷 suntingting 22566"
    "张雪朋 zhangxuepeng 22605"
    "潘耀鹏 panyaopeng 22748"
    "王晓彬 wangxiaobin 23292"
    "张佳奇 zhangjiaqi 23701"
    "高嵩 gaosong 24008"
    "王胜元 wangshengyuan 24449"
    "翟鹏 zhaipeng 24695"
    "陈可帅 chenkeshuai 31884"
    "郭锴 guokai 33099"
    "谭新璐 tanxinlu 07786"
    "唐成 tangcheng 11233"
    "陈蕊蕊 chenruirui 12219"
    "李晓浩 lixiaohao 12979"
    "黄伟伟 huangweiwei 13058"
    "于钱钱 yuqianqian 16552"
    "张春棋 zhangchunqi 18979"
    "沈传康 shenchuankang 19393"
    "陈远杰 chenyuanjie 20008"
    "王华辉 wanghuahui 21425"
    "曾健航 zengjianhang 21737"
    "陈怿 chenyi 22501"
    "侯晶晶 houjingjing 22704"
    "叶钊志 yezhaozhi 22976"
    "杨洁 yangjie 05534"
    "张苹 zhangping 09095"
    "刘海丹 liuhaidan 09104"
    "马晓忠 maxiaozhong 12899"
    "袁廷坤 yuantingkun 17269"
    "赵江地 zhaojiangdi 22106"
    "张磊 zhanglei 22442"
    "付惠泉 fuhuiquan 22570"
    "欧阳宁 ouyangning 33408"
    "林方钰 linfangyu 41911"
    "梅海涛 meihaitao 08958"
    "蔺云雷 linyunlei 22834"
    "王景斌 wangjingbin 06681"
    "常露 changlu 07281"
    "李云 liyun 09690"
    "陈子超 chenzichao 11179"
    "朱丰伟 zhufengwei 12902"
    "周婉 zhouwan 14681"
    "乔德跃 qiaodeyue 15205"
    "孙振强 sunzhenqiang 15535"
    "赵丹 zhaodan 16371"
    "滕甲雷 tengjialei 17577"
    "王淼 wangmiao 18176"
    "周文迪 zhouwendi 22487"
    "陈玉玲 chenyuling 22569"
    "赖慧雯 laihuiwen 28892"
    "李涛 litao 30158"
    "朱海锋 zhuhaifeng 54772"
    "李逸哲 liyizhe 59453"
    "谢岢洋 xiekeyang 17752"
)

echo "=========================================="
echo "批量创建htpasswd用户"
echo "密码文件: $PASSWORD_FILE"
echo "默认密码: $DEFAULT_PASSWORD"
echo "用户总数: ${#USERS[@]}"
echo "=========================================="
echo ""

# 检查htpasswd命令是否存在
if ! command -v htpasswd &> /dev/null; then
    echo "错误: htpasswd命令未找到，请先安装apache2-utils"
    echo "Ubuntu/Debian: sudo apt-get install apache2-utils"
    echo "CentOS/RHEL: sudo yum install httpd-tools"
    exit 1
fi

# 创建密码文件（如果不存在）
if [ ! -f "$PASSWORD_FILE" ]; then
    echo "创建新的密码文件: $PASSWORD_FILE"
    touch "$PASSWORD_FILE"
fi

# 计数器
success_count=0
fail_count=0

# 遍历用户列表
for user_info in "${USERS[@]}"; do
    # 解析用户信息
    read -r name pinyin emp_id <<< "$user_info"
    
    # 用户名 = 全拼 + 工号（保留前导零）
    username="${pinyin}${emp_id}"
    
    echo "处理用户: $name ($username)"
    
    # 使用htpasswd添加用户，-b参数允许从命令行传入密码
    if htpasswd -mb "$PASSWORD_FILE" "$username" "$DEFAULT_PASSWORD" > /dev/null 2>&1; then
        echo "  ✓ 成功添加/更新用户: $username"
        ((success_count++))
    else
        echo "  ✗ 添加用户失败: $username"
        ((fail_count++))
    fi
done

echo ""
echo "=========================================="
echo "批量创建完成"
echo "成功: $success_count 个用户"
echo "失败: $fail_count 个用户"
echo "=========================================="

# 显示密码文件内容
echo ""
echo "密码文件内容预览:"
echo "----------------------------------------"
if [ -f "$PASSWORD_FILE" ]; then
    cat "$PASSWORD_FILE"
fi
echo "----------------------------------------"