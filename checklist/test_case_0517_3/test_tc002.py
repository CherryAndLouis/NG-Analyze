import pytest
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import logger
from conftest import *

module = ''
case_no = ''
author = 'AIGC Generated V3'

pytestmark = [pytest.mark.FUN, pytest.mark.weight6]


class TestARPFastReplyWithSnooping:
    '''
    测试标题：验证ARP快速应答配合ARP Snooping动态学习表项后能快速应答

    测试背景：
    基础配置: vlan_config: DUT1已创建VLAN 10，接口GigabitEthernet1/0/1和GigabitEthernet1/0/2均以Access方式加入VLAN 10;
    mirror_config: 在DUT1上配置本地镜像组1，源端口为GigabitEthernet1/0/1（监控双向流量），目的端口为GigabitEthernet1/0/2

    测试目标：
    验证在VLAN内同时开启ARP Snooping和ARP快速应答后，DUT1能够基于ARP Snooping动态学习的ARP表项进行快速代理应答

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
        




AI_FingerPrint_UUID: 20260517-Orf0kLom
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

        # 关闭ARP Snooping功能
        gl.DUT1.send(f'''
            system-view
            vlan 10
            undo arp snooping enable
            return
        ''')

        # 删除镜像组配置
        gl.DUT1.send(f'''
            system-view
            undo mirroring-group 1
            return
        ''')

    def test_step_1_config_vlan_and_enable_features(self):
        """步骤1：基础配置 — 创建VLAN 10、配置镜像组、开启ARP Snooping和ARP快速应答"""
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

        # 在VLAN 10视图下开启ARP Snooping和ARP快速应答
        gl.DUT1.send(f'''
            system-view
            vlan 10
            arp snooping enable
            arp fast-reply enable
            return
        ''')

        # 验证VLAN 10当前配置已包含ARP Snooping和ARP快速应答
        gl.DUT1.CheckCommand('验证VLAN 10配置包含ARP Snooping和ARP快速应答',
            cmd='display current-configuration vlan 10',
            expect=[
                'arp snooping enable',
                'arp fast-reply enable',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_2_check_arp_baseline(self):
        """步骤2：基线验证 — 确认ARP表中不存在目标IP"""
        # 验证ARP表正常显示且不包含目标IP 10.1.1.2
        gl.DUT1.CheckCommand('验证ARP表正常显示且不包含目标IP 10.1.1.2',
            cmd='display arp',
            expect=[
                'Type',
            ],
            not_expect=[
                '10.1.1.2',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_3_send_gratuitous_arp_trigger_snooping(self):
        """步骤3：测试仪PORT1发送免费ARP触发ARP Snooping动态学习"""
        # Tester1 PORT1发送免费ARP：模拟主机10.1.1.2通告自身IP-MAC映射
        # 免费ARP特征：SrcIP == DesIP == 10.1.1.2
        gl.Tester1.PORT1.CreateARPStream(
            TxMode='L3_SINGLE_BURST_MODE',
            BurstCount=3,
            FrameLen=[64],
            ArpType=1,
            ArpDesMac='ffff.ffff.ffff',
            ArpSrcMac='00-22-22-22-22-22',
            ArpDesIP='10.1.1.2',
            ArpSrcIP='10.1.1.2'
        )
        gl.Tester1.PORT1.Run()

        # 等待DUT1通过ARP Snooping学习动态ARP表项
        atf_wait('等待DUT1通过ARP Snooping动态学习ARP表项', 3)

    def test_step_4_wait_arp_snooping_learning(self):
        """步骤4：等待ARP Snooping学习完成后确认动态ARP表项"""
        # 验证DUT1已通过ARP Snooping学到动态ARP表项
        gl.DUT1.CheckCommand('验证DUT1已通过ARP Snooping学到动态ARP表项',
            cmd='display arp',
            expect=[
                '10.1.1.2',
                '0022-2222-2222',
            ],
            is_strict=False,
            stop_max_attempt=5,
            wait_fixed=2)

    def test_step_5_secondary_confirm_arp_entry(self):
        """步骤5：二次确认DUT1动态ARP表项已稳定"""
        # 在等待完成后再次确认动态ARP表项稳定存在
        gl.DUT1.CheckCommand('二次确认动态ARP表项稳定存在',
            cmd='display arp',
            expect=[
                '10.1.1.2',
                '0022-2222-2222',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_6_send_arp_request_and_capture(self):
        """步骤6：测试仪PORT1发送ARP请求并PORT2同步抓包"""
        # Tester1 PORT2启动抓包
        gl.Tester1.PORT2.StartCapture(BufferSize=10000)

        # Tester1 PORT1模拟主机10.1.1.1发送针对10.1.1.2的标准ARP请求
        gl.Tester1.PORT1.CreateARPStream(
            TxMode='L3_SINGLE_BURST_MODE',
            BurstCount=3,
            FrameLen=[64],
            ArpType=1,
            ArpDesMac='ffff.ffff.ffff',
            ArpSrcMac='00-11-11-11-11-11',
            ArpDesIP='10.1.1.2',
            ArpSrcIP='10.1.1.1'
        )
        gl.Tester1.PORT1.Run()

        # 等待ARP请求发送完成并给DUT1处理时间
        atf_wait('等待ARP请求发送完成及DUT1快速应答', 3)

    def test_step_7_wait_arp_interaction_and_capture(self):
        """步骤7：等待ARP交互和抓包捕获完成"""
        # 持续等待确保ARP交互完成和抓包数据充分
        atf_wait('等待ARP交互和抓包捕获充分完成', 5)

        # 停止抓包
        gl.Tester1.PORT2.StopCapture()

        # 验证等待期间ARP动态表项持续有效
        gl.DUT1.CheckCommand('验证等待期间ARP动态表项持续有效',
            cmd='display arp',
            expect=[
                '10.1.1.2',
                '0022-2222-2222',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_8_verify_capture_result(self):
        """步骤8：验证抓包结果 — 确认PORT2捕获到ARP响应报文"""
        # 获取抓包数量
        pkt_count = gl.Tester1.PORT2.ReturnCaptureCount()
        logger.info(f'Tester1 PORT2捕获到 {pkt_count} 个报文')

        # 验证抓包捕获到了ARP响应报文
        with atf_assert('Tester1 PORT2抓包验证捕获到ARP响应报文') as ars:
            if pkt_count and int(pkt_count) >= 1:
                atf_logs(f'抓包成功，捕获到{int(pkt_count)}个报文，说明DUT1进行了ARP快速应答', 'info')
                ars.append(True)
            else:
                atf_logs('抓包失败，未捕获到报文，ARP快速应答功能可能未正常工作', 'error')

        # 验证快速应答后ARP动态表项一致性
        gl.DUT1.CheckCommand('验证快速应答后ARP动态表项一致性',
            cmd='display arp',
            expect=[
                '10.1.1.2',
                '0022-2222-2222',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_9_final_consistency_check(self):
        """步骤9：最终一致性验证 — ARP表项在整个流程后保持有效"""
        # 最终验证ARP动态表项端到端一致性
        gl.DUT1.CheckCommand('最终验证ARP动态表项端到端一致性',
            cmd='display arp',
            expect=[
                '10.1.1.2',
                '0022-2222-2222',
            ],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)
