# PPPoE Client KE文档（云端缺失，本地补充）

**来源**: 本地KE库（/home/h16540/project/h16540/测试仪操作/测试仪模拟PPPoE用户上下线/）
**云端状态**: ❌ design_ke中只返回设备PPPoE配置，无测试仪模拟内容
**补充原因**: example_ke和design_ke均未包含PPPoE Client测试仪模拟代码

---

## PPPoE用户上下线方法

### 适用场景
测试仪模拟PPPoE客户端，进行PPPoE拨号、认证、上下线测试

### 设备要求
- 设备类型: STM (SMB测试仪)
- RouterType: "PPPoEClient"

### 完整代码示例

\`\`\`python
def test_step_1_pppoe_client_online(self):
    """步骤1: PPPoE客户端拨号上线"""
    atf_logs('步骤1: PPPoE客户端拨号上线', 'info')

    # STM构造pppoev4用户上线
    pppoev4 = gl.STM.PORT1.CreateRouter(
        RouterType="PPPoEClient",
        RouterName="pppoev4",
        RouterId="192.0.0.1"
    )

    # 配置PPPoE会话参数
    pppoev4.SetSession(
        Count=1,
        AutoRetryNum=3,
        LocalMac="00:11:94:00:01:01",
        AuthenticationRole="chap",
        Username="TestMaster",
        Password="123456",
        PPPoERetransmitTimer=3,
        PPPoEMaxRetransmitCount=10,
        ConnectRate=10,
        DisconnectRate=10
    )

    # PPPoE拨号上线
    pppoev4.Enable()

    # 启动Router
    gl.STM.PORT1.StartRouter()

    # 验证上线成功
    gl.DUT1.CheckCommand(
        '检查PPPoE会话建立',
        cmd='display pppoe-session',
        expect=['PPPoE'],
        expect_count=1,
        stop_max_attempt=10,
        wait_fixed=3
    )

    atf_logs('PPPoE客户端上线成功', 'info')


def test_step_2_pppoe_client_offline(self):
    """步骤2: PPPoE客户端下线"""
    atf_logs('步骤2: PPPoE客户端下线', 'info')

    # 下线pppoe用户
    gl.STM.PORT1.StopRouter()

    # 验证下线成功
    gl.DUT1.CheckCommand(
        '检查PPPoE会话清除',
        cmd='display pppoe-session',
        expect=[],
        not_expect=['PPPoE'],
        stop_max_attempt=5,
        wait_fixed=2
    )

    atf_logs('PPPoE客户端下线成功', 'info)


def teardown_class(cls):
    """清理PPPoE Router"""
    atf_logs('清理PPPoE Router', 'info')

    # 删除STM上的device
    gl.STM.PORT1.DestroyRouter()
\`\`\`

### 关键参数说明

| 参数 | 说明 | 示例值 |
|-----|------|--------|
| RouterType | Router类型 | "PPPoEClient" |
| RouterName | Router名称 | "pppoev4" |
| RouterId | Router ID | "192.0.0.1" |
| Count | 用户数量 | 1 |
| LocalMac | 客户端MAC | "00:11:94:00:01:01" |
| AuthenticationRole | 认证方式 | "chap" 或 "pap" |
| Username | 用户名 | "TestMaster" |
| Password | 密码 | "123456" |
| ConnectRate | 连接速率 | 10 |
| DisconnectRate | 断开速率 | 10 |

### 生命周期

1. **创建**: `CreateRouter(RouterType="PPPoEClient")`
2. **配置**: `SetSession()` - 配置认证参数
3. **上线**: `Enable()` + `StartRouter()`
4. **下线**: `StopRouter()`
5. **清理**: `DestroyRouter()`

### 注意事项

- PPPoE Client只能使用STM设备（SMB测试仪）
- 认证方式支持CHAP和PAP
- 需要预先在DUT上配置PPPoE服务器

---

**补充时间**: 2026-03-30
**文件大小**: 约3KB
