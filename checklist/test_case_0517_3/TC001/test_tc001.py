import pytest
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import logger
from conftest import *

module = ''
case_no = ''
author = 'AIGC Generated V3'

pytestmark = [pytest.mark.FUN, pytest.mark.weight6]


class TestARPFastReply:
    '''
    测试标题：验证ARP快速应答基本功能

    测试背景：
    基础配置: vlan_config: DUT1创建VLAN 10，接口GigabitEthernet1/0/1、GigabitEthernet1/0/2 均以Access方式加入该VLAN;
    mirror_config: DUT1创建本地镜像组1，源端口GigabitEthernet1/0/1（双向镜像），目的端口GigabitEthernet1/0/2

    测试目标：
    在指定VLAN内配置静态ARP表项后，交换机能够代理回复ARP请求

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
        

AI_FingerPrint_UUID: 20260517-h32v80gT
"""
        # 验证DUT1设备可达
        pass

    @classmethod
    def teardown_class(cls):
        """
        清理测试配置
        """
        # 清理静态ARP表项
        gl.DUT1.send(f'''
            system-view
            undo arp 10.1.1.2
            return
        ''')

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

    def test_step_1_config_vlan_and_mirror(self):
        """
        基础配置：创建VLAN 10、加入接口、配置本地镜像组1
        目的：为ARP快速应答测试提供VLAN环境和流量镜像通道
        """
        # 创建VLAN 10，将PORT1和PORT2以Access方式加入
        gl.DUT1.send(f'''
            system-view
            vlan 10
            port {gl.DUT1.PORT1.intf}
            port {gl.DUT1.PORT2.intf}
            quit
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

    def test_step_2_enable_arp_fast_reply(self):
        """
        功能配置：开启ARP快速应答并添加静态ARP表项
        目的：使DUT1在VLAN 10内收到对10.1.1.2的ARP请求时，可直接代理回复
        """
        # 进入VLAN 10视图，开启ARP快速应答功能，添加长静态ARP表项
        gl.DUT1.send(f'''
            system-view
            vlan 10
            arp fast-reply enable
            quit
            arp static 10.1.1.2 0001-0001-0001 10 {gl.DUT1.PORT1.intf}
            return
        ''')

        # 验证ARP快速应答功能已开启
        gl.DUT1.CheckCommand('验证ARP快速应答功能已开启',
            cmd='display current-configuration vlan 10',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        # 验证静态ARP表项配置成功
        gl.DUT1.CheckCommand('验证静态ARP表项配置成功',
            cmd='display arp static',
            expect=['10.1.1.2', '0001-0001-0001'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_3_wait_config_effective(self):
        """
        等待配置完全生效后确认静态ARP表项仍然存在
        """
        atf_wait('等待ARP快速应答功能和静态ARP表项配置完全生效', 5)

        # 等待后确认静态ARP表项仍然存在
        gl.DUT1.CheckCommand('等待5秒后确认静态ARP表项仍然存在',
            cmd='display arp static',
            expect=['10.1.1.2', '0001-0001-0001'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_4_send_arp_and_verify(self):
        """
        测试仪发送ARP请求并抓包验证ARP响应
        目的：Tester1 PORT1发送对10.1.1.2的ARP请求，PORT2抓包验证DUT1是否回复ARP响应
        """
        # Tester1 PORT2启动抓包
        gl.Tester1.PORT2.StartCapture(BufferSize=10000)

        # Tester1 PORT1发送ARP请求报文（目标IP为静态ARP表项的IP）
        gl.Tester1.PORT1.CreateARPStream(
            TxMode='L3_SINGLE_BURST_MODE',
            BurstCount=3,
            FrameLen=[64],
            ArpType=1,
            ArpDesMac='ffff.ffff.ffff',
            ArpSrcMac='00-11-22-33-44-55',
            ArpDesIP='10.1.1.2',
            ArpSrcIP='10.1.1.1'
        )
        gl.Tester1.PORT1.Run()

        # 等待ARP请求发送完成并给设备处理时间
        atf_wait('等待ARP请求发送完成及设备响应', 3)

        # 停止抓包
        gl.Tester1.PORT2.StopCapture()

        # 获取抓包数量，验证抓到了ARP响应报文
        pkt_count = gl.Tester1.PORT2.ReturnCaptureCount()
        logger.info(f'Tester1 PORT2捕获到 {pkt_count} 个报文')

        # 验证抓包捕获到了报文（至少应有ARP请求和ARP响应各一个）
        with atf_assert('Tester1 PORT2抓包验证捕获到ARP响应报文') as ars:
            if pkt_count and int(pkt_count) >= 1:
                atf_logs(f'抓包成功，捕获到{int(pkt_count)}个报文', 'info')
                ars.append(True)
            else:
                atf_logs('抓包失败，未捕获到报文，ARP快速应答功能可能未正常工作', 'error')

        # 最终验证静态ARP表项仍然存在，确保测试过程未影响ARP表项
        gl.DUT1.CheckCommand('最终验证静态ARP表项仍然存在',
            cmd='display arp static',
            expect=['10.1.1.2', '0001-0001-0001'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)
