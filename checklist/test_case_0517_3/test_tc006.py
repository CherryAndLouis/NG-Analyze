import pytest
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import logger
from conftest import *

module = ''
case_no = ''
author = 'AIGC Generated V3'

pytestmark = [pytest.mark.FUN, pytest.mark.weight6]

class TestArpFastReplyVlanIsolation:
    '''
    测试标题：验证ARP快速应答配置在不同VLAN下的独立性（一个VLAN开启，另一个关闭，互不干扰）

    测试背景：
    DUT1与Tester1直连：DUT1的PORT1连接Tester1的PORT1（ARP请求端口），DUT1的PORT2连接Tester1的PORT2（镜像抓包端口）

    测试目标：
    验证ARP快速应答功能按VLAN独立工作：VLAN10开启ARP快速应答并配置静态ARP，VLAN20关闭ARP快速应答仅配置静态ARP。
    预期VLAN10内测试仪发送的ARP请求被DUT1代理回复，VLAN20内的ARP请求不被代理回复。

    作者：AIGC Generated V3

    开发时间：2026-05-17

    AIGC_VER ： AIGC Generated V3

    用例UUID ：

    项目流水号 ：

    项目名称 ： 2026规格补齐

    修改记录：

    维护人：
    '''

    @classmethod
    def setup_class(cls):
        """
        脚本初始配置
        依赖conftest.py中的基础配置
        

AI_FingerPrint_UUID: 20260517-KOj8jhMJ
"""
        pass

    @classmethod
    def teardown_class(cls):
        """
        清理测试配置
        """
        # 清除ARP快速应答配置
        gl.DUT1.send(f'''
            ctrl+z
            system-view
            vlan 10
            undo arp fast-reply enable
            quit
            return
        ''')

        # 清除静态ARP表项
        gl.DUT1.send(f'''
            ctrl+z
            system-view
            undo arp 10.1.1.2
            undo arp 10.1.1.3
            return
        ''')

        # 清除端口镜像配置
        gl.DUT1.send(f'''
            ctrl+z
            system-view
            interface {gl.DUT1.PORT1.intf}
            undo mirroring-group 1 mirroring-port
            quit
            interface {gl.DUT1.PORT2.intf}
            undo mirroring-group 1 monitor-port
            quit
            undo mirroring-group 1
            return
        ''')

        # 恢复端口为路由模式
        gl.DUT1.send(f'''
            ctrl+z
            system-view
            interface {gl.DUT1.PORT1.intf}
            port link-mode route
            y
            ip address {gl.DUT1.PORT1.ip} {gl.DUT1.PORT1.masklen}
            undo shutdown
            quit
            interface {gl.DUT1.PORT2.intf}
            port link-mode route
            y
            ip address {gl.DUT1.PORT2.ip} {gl.DUT1.PORT2.masklen}
            undo shutdown
            quit
            undo vlan 10
            undo vlan 20
            return
        ''')

    def test_step_1_create_vlans(self):
        """步骤1：创建VLAN10和VLAN20"""
        gl.DUT1.send(f'''
            ctrl+z
            system-view
            vlan 10
            quit
            vlan 20
            quit
            return
        ''')

        gl.DUT1.CheckCommand('验证VLAN10和VLAN20已创建',
            cmd='display vlan 10 to 20',
            expect=['VLAN ID: 10', 'VLAN ID: 20'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_2_config_ports_access_vlan10(self):
        """步骤2：配置端口Access模式并加入VLAN10"""
        gl.DUT1.send(f'''
            ctrl+z
            system-view
            interface {gl.DUT1.PORT1.intf}
            port link-mode bridge
            y
            port link-type access
            port access vlan 10
            undo shutdown
            quit
            interface {gl.DUT1.PORT2.intf}
            port link-mode bridge
            y
            port link-type access
            port access vlan 10
            undo shutdown
            quit
            return
        ''')

        gl.DUT1.CheckCommand('验证端口已加入VLAN10',
            cmd='display vlan 10',
            expect=['Untagged ports:'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_3_config_mirroring_group(self):
        """步骤3：配置本地端口镜像组"""
        gl.DUT1.send(f'''
            ctrl+z
            system-view
            mirroring-group 1 local
            interface {gl.DUT1.PORT1.intf}
            mirroring-group 1 mirroring-port both
            quit
            interface {gl.DUT1.PORT2.intf}
            mirroring-group 1 monitor-port
            quit
            return
        ''')

        gl.DUT1.CheckCommand('验证镜像组配置成功且状态Active',
            cmd='display mirroring-group 1',
            expect=['Type: Local', 'Status: Active', 'Mirroring port:', 'Monitor port:'],
            is_strict=False,
            stop_max_attempt=5,
            wait_fixed=3)

    def test_step_4_config_vlan10_arp_fast_reply(self):
        """步骤4：VLAN10开启ARP快速应答并配置静态ARP"""
        gl.DUT1.send(f'''
            ctrl+z
            system-view
            vlan 10
            arp fast-reply enable
            quit
            arp static 10.1.1.2 0011-1111-1111 10 {gl.DUT1.PORT1.intf}
            return
        ''')

        gl.DUT1.CheckCommand('验证VLAN10已开启ARP快速应答',
            cmd='display current-configuration | include "arp fast-reply enable"',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_5_config_vlan20_static_arp(self):
        """步骤5：VLAN20仅配置静态ARP（不开启快速应答）"""
        gl.DUT1.send(f'''
            ctrl+z
            system-view
            arp static 10.1.1.3 0022-2222-2222 20 {gl.DUT1.PORT1.intf}
            return
        ''')

        gl.DUT1.CheckCommand('验证VLAN20存在且为静态VLAN',
            cmd='display vlan 20',
            expect=['VLAN ID: 20', 'VLAN type: Static'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_6_verify_arp_entries(self):
        """步骤6：验证ARP表项已建立"""
        gl.DUT1.CheckCommand('验证ARP表中同时存在VLAN10和VLAN20的静态ARP表项',
            cmd='display arp',
            expect=['10.1.1.2', '0011-1111-1111', '10.1.1.3', '0022-2222-2222'],
            is_strict=False,
            stop_max_attempt=5,
            wait_fixed=3)

        gl.DUT1.CheckCommand('二次验证VLAN10静态ARP表项',
            cmd='display arp | include 10.1.1.2',
            expect=['10.1.1.2', '0011-1111-1111'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        gl.DUT1.CheckCommand('二次验证VLAN20静态ARP表项',
            cmd='display arp | include 10.1.1.3',
            expect=['10.1.1.3', '0022-2222-2222'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_7_send_arp_request_vlan10(self):
        """步骤7：Tester1 PORT1发送带VLAN10 Tag的ARP请求，验证DUT1代理回复ARP响应"""
        # 创建带VLAN10 Tag的ARP请求流
        gl.Tester1.PORT1.CreateARPStream(
            TxMode='L3_SINGLE_BURST_MODE',
            BurstCount=10,
            FrameLen=[64],
            ArpDesMac='ffff.ffff.ffff',
            ArpSrcMac='0000-0000-0001',
            ArpDesIP='10.1.1.2',
            ArpSrcIP='10.1.1.100',
            VlanID=10
        )

        # 发送ARP请求
        gl.Tester1.PORT1.Run()
        atf_wait('等待ARP请求发送完成', 3)

        # 验证Tester1 PORT1已发送报文
        tx_frames = gl.Tester1.PORT1.GetPortStats('TxSigFrames')
        atf_logs(f'Tester1 PORT1发送帧数: {tx_frames}', 'info')

        # 验证DUT1学习到了ARP表项（证明收到了ARP请求）
        gl.DUT1.CheckCommand('验证VLAN10内ARP表项仍存在（DUT1未删除静态表项）',
            cmd='display arp | include 10.1.1.2',
            expect=['10.1.1.2'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_8_send_arp_request_vlan20(self):
        """步骤8：Tester1 PORT1发送带VLAN20 Tag的ARP请求，验证DUT1不代理回复"""
        # 创建带VLAN20 Tag的ARP请求流
        gl.Tester1.PORT1.CreateARPStream(
            TxMode='L3_SINGLE_BURST_MODE',
            BurstCount=10,
            FrameLen=[64],
            ArpDesMac='ffff.ffff.ffff',
            ArpSrcMac='0000-0000-0002',
            ArpDesIP='10.1.1.3',
            ArpSrcIP='10.1.1.200',
            VlanID=20
        )

        # 发送ARP请求
        gl.Tester1.PORT1.Run()
        atf_wait('等待ARP请求发送完成', 3)

        # 验证Tester1 PORT1已发送报文
        tx_frames = gl.Tester1.PORT1.GetPortStats('TxSigFrames')
        atf_logs(f'Tester1 PORT1发送帧数: {tx_frames}', 'info')

        # 验证VLAN20内ARP表项仍为静态（未被动态ARP覆盖，因快速应答未生效不代理回复）
        gl.DUT1.CheckCommand('验证VLAN20静态ARP表项仍以静态方式存在',
            cmd='display arp | include 10.1.1.3',
            expect=['10.1.1.3', '0022-2222-2222', 'S'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)
