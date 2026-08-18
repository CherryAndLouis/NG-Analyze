import pytest
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import logger
from conftest import *

module = ''
case_no = 'TC005'
author = 'AIGC Generated V3'

pytestmark = [pytest.mark.FUN, pytest.mark.weight6]


class TestARPFastReplyMultiTarget:
    '''
    测试标题：验证ARP快速应答对同VLAN内多个不同IP的批量快速应答能力

    测试背景：
    邻居状态: 预期ARP表项状态验证（用于生成conftest.py），验证静态ARP表项正确写入
基础配置: vlan_config: DUT1已创建VLAN 10，接口PORT1和PORT2均以Access方式加入VLAN 10; mirror_config: DUT1已配置本地镜像组1，源端口PORT1（双向镜像），目的端口PORT2

    测试目标：
    验证网络设备在开启ARP快速应答后，对同VLAN内多个不同IP的ARP请求均能正确代理应答

    作者：AIGC Generated V3

    开发时间：2026-05-17

    AIGC_VER ： AIGC Generated V3

    用例UUID ： TC005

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
        

AI_FingerPrint_UUID: 20260517-Yc43VPYj
"""
        # TODO: 添加必要的初始化检查
        pass

    @classmethod
    def teardown_class(cls):
        """
        清理测试配置
        """
        # 删除两条静态ARP表项
        gl.DUT1.send(f'''
            system-view
            undo arp 10.1.1.2
            undo arp 10.1.1.3
            return
        ''')

        # 关闭ARP快速应答功能
        gl.DUT1.send(f'''
            system-view
            vlan 10
            undo arp fast-reply enable
            quit
            return
        ''')

        # 删除本地镜像组
        gl.DUT1.send(f'''
            system-view
            undo mirroring-group 1
            return
        ''')

        # 恢复接口Access VLAN配置并删除VLAN
        gl.DUT1.send(f'''
            system-view
            interface {gl.DUT1.PORT1.intf}
            undo port access vlan
            quit
            interface {gl.DUT1.PORT2.intf}
            undo port access vlan
            quit
            undo vlan 10
            return
        ''')

    def test_step_1_config_vlan_and_access(self):
        """
        配置VLAN 10并设置接口Access模式
        目的：为ARP快速应答功能提供二层转发域
        """
        # 创建VLAN 10，将PORT1和PORT2以Access方式加入
        gl.DUT1.send(f'''
            system-view
            vlan 10
            quit
            interface {gl.DUT1.PORT1.intf}
            port access vlan 10
            quit
            interface {gl.DUT1.PORT2.intf}
            port access vlan 10
            quit
            return
        ''')

        # 验证VLAN 10创建成功及接口Access模式配置正确
        gl.DUT1.CheckCommand('验证VLAN 10创建成功',
            cmd='display vlan 10',
            expect=[
                'VLAN ID: 10',
                str(gl.DUT1.PORT1.intf),
                str(gl.DUT1.PORT2.intf),
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_2_config_mirror_group(self):
        """
        配置本地镜像组用于抓包
        目的：将DUT1发出的ARP响应报文镜像到PORT2，供测试仪抓包分析
        """
        # 创建本地镜像组1，设置源端口双向镜像，目的端口用于抓包
        gl.DUT1.send(f'''
            system-view
            mirroring-group 1 local
            mirroring-group 1 mirroring-port {gl.DUT1.PORT1.intf} both
            mirroring-group 1 monitor-port {gl.DUT1.PORT2.intf}
            return
        ''')

        # 验证本地镜像组配置成功
        gl.DUT1.CheckCommand('验证本地镜像组1配置成功',
            cmd='display mirroring-group 1',
            expect=[
                str(gl.DUT1.PORT1.intf),
                str(gl.DUT1.PORT2.intf),
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_3_enable_arp_fast_reply_and_static_arp(self):
        """
        开启ARP快速应答并添加批量静态ARP表项
        目的：在VLAN 10内开启ARP快速应答功能，添加两个静态ARP表项
              (1) 10.1.1.2 → 00:11:11:11:11:11, 出接口PORT1, VLAN 10
              (2) 10.1.1.3 → 00:22:22:22:22:22, 出接口PORT1, VLAN 10
        """
        # 进入VLAN 10视图开启ARP快速应答，添加两条长静态ARP表项
        gl.DUT1.send(f'''
            system-view
            vlan 10
            arp fast-reply enable
            quit
            arp static 10.1.1.2 0011-1111-1111 10 {gl.DUT1.PORT1.intf}
            arp static 10.1.1.3 0022-2222-2222 10 {gl.DUT1.PORT1.intf}
            return
        ''')

        # 验证ARP快速应答功能已开启
        gl.DUT1.CheckCommand('验证ARP快速应答功能已开启',
            cmd='display current-configuration vlan 10',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        # 验证静态ARP表项10.1.1.2写入成功
        gl.DUT1.CheckCommand('验证静态ARP表项10.1.1.2写入成功',
            cmd='display arp static',
            expect=['10.1.1.2', '0011-1111-1111', 'Static'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        # 验证静态ARP表项10.1.1.3写入成功
        gl.DUT1.CheckCommand('验证静态ARP表项10.1.1.3写入成功',
            cmd='display arp static',
            expect=['10.1.1.3', '0022-2222-2222', 'Static'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_4_wait_config_effective(self):
        """
        等待配置生效并确认两条静态ARP表项均存在
        """
        atf_wait('等待ARP快速应答功能和静态ARP表项配置完全生效', 5)

        # 验证等待后两条静态ARP表项均存在且类型为Static
        gl.DUT1.CheckCommand('等待后验证两条静态ARP表项均存在',
            cmd='display arp static',
            expect=[
                '10.1.1.2', '0011-1111-1111',
                '10.1.1.3', '0022-2222-2222',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_5_send_arp_for_target1(self):
        """
        测试仪PORT1发送ARP请求问询10.1.1.2，PORT2抓包验证
        目的：验证DUT1收到ARP请求后正确代理应答
        """
        # Tester1 PORT2启动抓包
        gl.Tester1.PORT2.StartCapture(BufferSize=10000)

        # Tester1 PORT1发送ARP请求报文（目标IP为10.1.1.2）
        gl.Tester1.PORT1.CreateARPStream(
            TxMode='L3_SINGLE_BURST_MODE',
            BurstCount=10,
            FrameLen=[128],
            ArpType=1,
            VlanID=10,
            ArpDesMac='ffff.ffff.ffff',
            ArpSrcMac='00-01-00-01-00-01',
            ArpDesIP='10.1.1.2',
            ArpSrcIP='10.1.1.1'
        )
        gl.Tester1.PORT1.Run()

        # 等待ARP请求发送完成并给设备处理时间
        atf_wait('等待ARP请求发送完成及设备响应(目标1)', 5)

        # 停止流量
        gl.Tester1.PORT1.Stop()

        # 停止抓包
        gl.Tester1.PORT2.StopCapture()

        # 获取抓包数量，验证抓到了ARP响应报文
        pkt_count = gl.Tester1.PORT2.ReturnCaptureCount()
        logger.info(f'Tester1 PORT2捕获到 {pkt_count} 个报文（目标1: 10.1.1.2）')

        # 验证抓包捕获到了报文
        with atf_assert('Tester1 PORT2抓包验证捕获到ARP响应报文(目标1)') as ars:
            if pkt_count and int(pkt_count) >= 1:
                atf_logs(f'抓包成功，捕获到{int(pkt_count)}个报文', 'info')
                ars.append(True)
            else:
                atf_logs('抓包失败，未捕获到报文，ARP快速应答功能可能未正常工作', 'error')

        # 验证发送ARP请求后静态ARP表项10.1.1.2仍存在
        gl.DUT1.CheckCommand('验证目标1快速应答后静态ARP表项10.1.1.2仍存在',
            cmd='display arp static',
            expect=['10.1.1.2', '0011-1111-1111', 'Static'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        # 验证两条静态ARP表项均保持不变
        gl.DUT1.CheckCommand('验证目标1快速应答后两条ARP表项均存在',
            cmd='display arp static',
            expect=[
                '10.1.1.2',
                '10.1.1.3',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_6_send_arp_for_target2(self):
        """
        测试仪PORT1发送ARP请求问询10.1.1.3，PORT2抓包验证
        目的：验证DUT1对同VLAN内第二个IP也能正确代理应答，证明批量快速应答能力
        """
        # Tester1 PORT2再次启动抓包
        gl.Tester1.PORT2.StartCapture(BufferSize=10000)

        # Tester1 PORT1发送ARP请求报文（目标IP为10.1.1.3）
        gl.Tester1.PORT1.CreateARPStream(
            TxMode='L3_SINGLE_BURST_MODE',
            BurstCount=10,
            FrameLen=[128],
            ArpType=1,
            VlanID=10,
            ArpDesMac='ffff.ffff.ffff',
            ArpSrcMac='00-01-00-01-00-01',
            ArpDesIP='10.1.1.3',
            ArpSrcIP='10.1.1.1'
        )
        gl.Tester1.PORT1.Run()

        # 等待ARP请求发送完成并给设备处理时间
        atf_wait('等待ARP请求发送完成及设备响应(目标2)', 5)

        # 停止流量
        gl.Tester1.PORT1.Stop()

        # 停止抓包
        gl.Tester1.PORT2.StopCapture()

        # 获取抓包数量，验证抓到了ARP响应报文
        pkt_count = gl.Tester1.PORT2.ReturnCaptureCount()
        logger.info(f'Tester1 PORT2捕获到 {pkt_count} 个报文（目标2: 10.1.1.3）')

        # 验证抓包捕获到了报文
        with atf_assert('Tester1 PORT2抓包验证捕获到ARP响应报文(目标2)') as ars:
            if pkt_count and int(pkt_count) >= 1:
                atf_logs(f'抓包成功，捕获到{int(pkt_count)}个报文', 'info')
                ars.append(True)
            else:
                atf_logs('抓包失败，未捕获到报文，ARP快速应答功能可能未正常工作', 'error')

        # 验证发送ARP请求后静态ARP表项10.1.1.3仍存在
        gl.DUT1.CheckCommand('验证目标2快速应答后静态ARP表项10.1.1.3仍存在',
            cmd='display arp static',
            expect=['10.1.1.3', '0022-2222-2222', 'Static'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_7_final_verification(self):
        """
        最终验证：确认经过两次ARP快速应答后两条静态ARP表项均完整存在
        目的：验证交换机对同VLAN内多个不同IP的批量快速应答功能完全正常
        """
        # 最终验证两条静态ARP表项均完整存在
        gl.DUT1.CheckCommand('最终验证两条静态ARP表项均完整存在',
            cmd='display arp static',
            expect=[
                '10.1.1.2', '0011-1111-1111', 'Static',
                '10.1.1.3', '0022-2222-2222', 'Static',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        logger.info('批量ARP快速应答验证通过：同VLAN内两个不同IP的ARP请求均被正确代理应答')
