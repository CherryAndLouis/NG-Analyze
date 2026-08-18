import pytest
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import logger
from conftest import *

module = ''
case_no = ''
author = 'AIGC Generated V3'

pytestmark = [pytest.mark.FUN, pytest.mark.weight6]


class TestARPFastReplyNoEntry:
    '''
    测试标题：验证开启ARP快速应答但无对应ARP表项时，交换机不响应ARP请求（避免错误应答）

    测试背景：
    基础配置: DUT1创建VLAN 10，接口GigabitEthernet1/0/1、GigabitEthernet1/0/2均以Access方式加入该VLAN;
    mirror_config: DUT1创建本地镜像组1，源端口GigabitEthernet1/0/1（双向镜像），目的端口GigabitEthernet1/0/2

    测试目标：
    验证在VLAN内开启ARP快速应答但无对应ARP表项时，交换机不响应ARP请求（避免错误应答）

    作者：AIGC Generated V3

    开发时间：2026-05-17

    AIGC_VER ： AIGC Generated V3

    用例UUID ：

    项目流水号 ：

    项目名称 ：2026规格补齐

    修改记录：

    维护人：
    '''

    @classmethod
    def setup_class(cls):
        """
        脚本初始配置
        依赖conftest.py中的基础配置
        

AI_FingerPrint_UUID: 20260517-qbxvI16I
"""
        pass

    @classmethod
    def teardown_class(cls):
        """
        清理测试配置
        """
        # 关闭ARP快速应答功能
        gl.DUT1.send(f'''
            system-view
            vlan 10
            undo arp fast-reply enable
            return
        ''')

        # 删除镜像组配置
        gl.DUT1.send(f'''
            system-view
            undo mirroring-group 1
            return
        ''')

    def test_step_1_config_vlan_mirror_and_arp_fast_reply(self):
        """
        步骤1：基础配置 — 创建VLAN 10、配置镜像组、开启ARP快速应答
        目的：为ARP快速应答无表项测试提供VLAN环境和流量镜像通道，并开启ARP快速应答
        """
        # 创建VLAN 10，将PORT1和PORT2以Access方式加入
        gl.DUT1.send(f'''
            system-view
            vlan 10
            port {gl.DUT1.PORT1.intf}
            port {gl.DUT1.PORT2.intf}
            quit
        ''')

        # 配置本地镜像组1：源端口PORT1双向镜像，目的端口PORT2
        gl.DUT1.send(f'''
            system-view
            mirroring-group 1 local
            mirroring-group 1 mirroring-port {gl.DUT1.PORT1.intf} both
            mirroring-group 1 monitor-port {gl.DUT1.PORT2.intf}
            return
        ''')

        # 验证VLAN 10已创建且接口已加入
        gl.DUT1.CheckCommand('验证VLAN 10已创建且接口已加入',
            cmd='display vlan 10',
            expect=[
                str(gl.DUT1.PORT1.intf),
                str(gl.DUT1.PORT2.intf),
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        # 验证本地镜像组1配置成功
        gl.DUT1.CheckCommand('验证本地镜像组1配置成功',
            cmd='display mirroring-group 1',
            expect=[
                str(gl.DUT1.PORT1.intf),
                str(gl.DUT1.PORT2.intf),
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        # 在VLAN 10视图下开启ARP快速应答功能
        gl.DUT1.send(f'''
            system-view
            vlan 10
            arp fast-reply enable
            return
        ''')

        # 验证ARP快速应答功能已开启
        gl.DUT1.CheckCommand('验证VLAN 10已开启ARP快速应答功能',
            cmd='display current-configuration vlan 10',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_2_check_arp_baseline_no_entry(self):
        """
        步骤2：基线验证 — 确认ARP表中不存在目标IP 10.1.1.2
        目的：确保测试前DUT1上没有目标IP的ARP表项（无静态配置也无动态学习）
        """
        # 验证ARP表正常显示（命令有效）且不包含目标IP 10.1.1.2
        gl.DUT1.CheckCommand('验证ARP表正常显示且不包含目标IP 10.1.1.2',
            cmd='display arp',
            expect=['Type'],
            not_expect=['10.1.1.2'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_3_send_arp_request_and_capture(self):
        """
        步骤3：测试仪PORT1发送ARP请求并PORT2同步抓包
        目的：从测试仪PORT1发送目标IP为10.1.1.2的ARP请求，PORT2抓包监控有无ARP响应
        """
        # Tester1 PORT2启动抓包（捕获所有报文）
        gl.Tester1.PORT2.StartCapture(BufferSize=10000)

        # Tester1 PORT1发送对10.1.1.2的ARP请求（标准ARP Request, ArpType=1）
        gl.Tester1.PORT1.CreateARPStream(
            TxMode='L3_SINGLE_BURST_MODE',
            BurstCount=3,
            FrameLen=[64],
            ArpType=1,
            ArpDesMac='ffff.ffff.ffff',
            ArpSrcMac='00-11-33-33-33-33',
            ArpDesIP='10.1.1.2',
            ArpSrcIP='10.1.1.1'
        )
        gl.Tester1.PORT1.Run()

        # 等待ARP请求发送完成并给DUT1足够的处理时间
        atf_wait('等待ARP请求发送完成及DUT1处理', 5)

        # 停止抓包
        gl.Tester1.PORT2.StopCapture()

    def test_step_4_verify_no_arp_response(self):
        """
        步骤4：验证抓包结果 — 确认PORT2未捕获到ARP响应报文
        目的：验证DUT1因无对应ARP表项而未错误应答ARP请求
        """
        # 获取抓包数量
        pkt_count = gl.Tester1.PORT2.ReturnCaptureCount()
        logger.info(f'Tester1 PORT2捕获到 {pkt_count} 个报文')

        # 验证抓包未捕获到ARP响应（最多只有ARP请求报文）
        # 如果DUT1不响应，PORT2抓包可能只捕获到ARP请求（1个）或无报文
        # 注意：镜像源端口PORT1双向镜像，PORT1发出的ARP请求也会被镜像到PORT2
        with atf_assert('Tester1 PORT2抓包验证未捕获到ARP响应报文（DUT1无ARP表项不应响应）') as ars:
            if pkt_count is not None and int(pkt_count) <= 1:
                atf_logs(f'抓包结果符合预期，捕获到{int(pkt_count)}个报文（最多仅有ARP请求，无ARP响应），'
                         f'说明DUT1因无对应ARP表项而未错误应答', 'info')
                ars.append(True)
            elif pkt_count is not None and int(pkt_count) > 1:
                atf_logs(f'抓包捕获到{int(pkt_count)}个报文（超过1个），'
                         f'可能存在意外的ARP响应，请检查DUT1的ARP表项', 'error')
            else:
                atf_logs('抓包结果为空，符合预期（无ARP响应）', 'info')
                ars.append(True)

    def test_step_5_verify_arp_table_still_clean(self):
        """
        步骤5：最终验证 — 确认ARP请求发送后DUT1仍无10.1.1.2的ARP表项
        目的：验证DUT1在收到ARP请求后未错误创建或学习到ARP表项
        """
        # 验证ARP表正常显示且仍然不包含目标IP 10.1.1.2
        gl.DUT1.CheckCommand('验证ARP请求后DUT1仍无目标IP 10.1.1.2的ARP表项',
            cmd='display arp',
            expect=['Type'],
            not_expect=['10.1.1.2'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)
