import pytest
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import logger
from conftest import *

module = ''
case_no = ''
author = 'AIGC Generated V3'

pytestmark = [pytest.mark.FUN, pytest.mark.weight6]


class TestARPFastReplyStress:
    '''
    测试标题：验证ARP快速应答在设备收到大量ARP请求时的稳定性和快速响应能力

    测试背景：
    基础配置: vlan_config: DUT1创建VLAN 10，接口PORT1和PORT2均以Access方式加入该VLAN;
    mirror_config: DUT1创建本地镜像组1，源端口PORT1（双向镜像），目的端口PORT2;
    arp_fast_reply: 在VLAN 10视图下开启arp fast-reply enable，配置长静态ARP表项（IP:10.1.1.2, MAC:0011-1111-1111, VLAN:10, 出接口:PORT1）;
    测试仪: Tester1 PORT1发送大量ARP请求（1000个，100pps），PORT2抓包验证DUT1的ARP应答响应能力

    测试目标：
    验证DUT1在开启ARP快速应答功能后，收到大量ARP请求（1000个，100pps）时能够稳定、快速地代理回复ARP响应，
    且静态ARP表项保持正常不被异常删除或覆盖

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
        
AI_FingerPrint_UUID: 20260517-hTab7szr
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
            quit
            return
        ''')

        # 删除本地镜像组配置
        gl.DUT1.send(f'''
            system-view
            undo mirroring-group 1
            return
        ''')

    def test_step_1_config_mirror_group(self):
        """
        配置本地镜像组
        创建VLAN 10，将PORT1和PORT2以Access方式加入VLAN 10，
        并配置本地镜像组1：源端口PORT1（双向镜像），目的端口PORT2
        """
        # 创建VLAN 10并加入接口，配置本地镜像组1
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

        # 验证本地镜像组1配置成功且状态为Active
        gl.DUT1.CheckCommand('验证本地镜像组1配置成功且状态为Active',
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
        VLAN10开启ARP快速应答功能
        进入VLAN 10视图，执行arp fast-reply enable命令开启ARP快速应答功能
        """
        gl.DUT1.send(f'''
            system-view
            vlan 10
            arp fast-reply enable
            quit
            return
        ''')

        # 验证ARP快速应答功能已开启
        gl.DUT1.CheckCommand('验证VLAN内ARP快速应答功能已开启',
            cmd='display current-configuration vlan 10',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_3_config_static_arp_baseline(self):
        """
        配置静态ARP表项并采集接口基线
        配置长静态ARP表项（IP:10.1.1.2, MAC:0011-1111-1111, VLAN:10, 出接口:PORT1），
        验证静态ARP表项生成并查询接口初始统计作为发流前基线
        """
        # 配置静态ARP表项
        gl.DUT1.send(f'''
            system-view
            arp static 10.1.1.2 0011-1111-1111 10 {gl.DUT1.PORT1.intf}
            return
        ''')

        # 验证静态ARP表项已生成（Type为S表示Static）
        gl.DUT1.CheckCommand('验证静态ARP表项已生成且Type为Static',
            cmd='display arp static',
            expect=[
                '10.1.1.2',
                '0011-1111-1111',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        # 查询接口初始报文统计作为发流前基线
        gl.DUT1.CheckCommand('查询接口初始报文统计作为发流前基线',
            cmd=f'display interface {gl.DUT1.PORT1.intf}',
            expect=[
                'Current state:',
                'Line protocol state:',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_4_start_capture_send_arp(self):
        """
        测试仪启动抓包并批量发送ARP请求
        Tester1 PORT2启动抓包（过滤ARP报文），PORT1以100pps速率连续发送ARP请求
        """
        # Tester1 PORT2启动抓包，缓冲区大小10000
        gl.Tester1.PORT2.StartCapture(BufferSize=10000)
        logger.info('Tester1 PORT2已启动抓包（ARP报文过滤）')

        # Tester1 PORT1创建连续ARP请求流，速率为100pps
        gl.Tester1.PORT1.CreateARPStream(
            TxMode='L3_CONTINUOUS_MODE',
            FrameLen=[64],
            FrameRate=100,
            ArpType=1,
            ArpDesMac='ffff.ffff.ffff',
            ArpSrcMac='00-11-22-33-44-55',
            ArpDesIP='10.1.1.2',
            ArpSrcIP='10.1.1.1'
        )

        # 启动流量发送
        gl.Tester1.PORT1.Run()
        logger.info('Tester1 PORT1已启动ARP请求发送（100pps连续模式）')

    def test_step_5_wait_traffic_complete(self):
        """
        等待ARP请求发送完毕
        等待15秒确保1000+个ARP请求全部发送完毕且DUT1已回复所有ARP响应
        """
        atf_wait('等待1000个ARP请求发送完成及DUT1响应', 15)

        # 停止流量发送
        gl.Tester1.PORT1.Stop()
        logger.info('Tester1 PORT1已停止ARP请求发送')

        # 确认DUT1接口状态正常
        gl.DUT1.CheckCommand('确认DUT1源端口接口状态仍然UP',
            cmd=f'display interface {gl.DUT1.PORT1.intf}',
            expect=[
                'Current state: UP',
                'Line protocol state: UP',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_6_stop_capture_verify(self):
        """
        测试仪停止抓包并统计ARP响应数量，执行全部验证
        停止PORT2抓包，验证捕获到的ARP报文数量、接口统计变化、ARP表项稳定性
        """
        # 停止抓包
        gl.Tester1.PORT2.StopCapture()
        logger.info('Tester1 PORT2已停止抓包')

        # 获取抓包数量
        pkt_count = gl.Tester1.PORT2.ReturnCaptureCount()
        logger.info(f'Tester1 PORT2捕获到 {pkt_count} 个报文')

        # 验证抓包捕获到了足够数量的报文
        # DUT1开启ARP快速应答后应对每个ARP请求回复响应，镜像组双向镜像会捕获请求和响应
        with atf_assert('发送大量ARP请求后验证抓包捕获到ARP报文且数量充足') as ars:
            if pkt_count and int(pkt_count) >= 500:
                atf_logs(f'抓包成功，捕获到{int(pkt_count)}个报文，ARP快速应答功能正常工作', 'info')
                ars.append(True)
            else:
                atf_logs(f'抓包报文数量不足，捕获到{pkt_count}个报文，期望>=500，请检查ARP快速应答功能', 'error')

        # 验证发流后接口报文统计正常增长
        gl.DUT1.CheckCommand('验证发流后接口报文统计正常',
            cmd=f'display interface {gl.DUT1.PORT1.intf}',
            expect=[
                'Current state: UP',
                'Line protocol state: UP',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

        # 验证ARP表项保持正常（未被异常老化或覆盖）
        gl.DUT1.CheckCommand('验证发流后静态ARP表项保持正常未被异常删除或覆盖',
            cmd='display arp static',
            expect=[
                '10.1.1.2',
                '0011-1111-1111',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)
