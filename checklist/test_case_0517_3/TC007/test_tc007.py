import pytest
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import logger
from conftest import *

module = ''
case_no = ''
author = 'AIGC Generated V3'

pytestmark = [pytest.mark.FUN, pytest.mark.weight6]


class TestArpFastReplyConfigPersistence:
    '''
    测试标题：验证ARP快速应答配置命令在VLAN视图下正确配置并可显示

    测试背景：
    邻居状态: ARP快速应答配置验证用例 — 本用例为纯配置下发及持久化验证，不涉及路由协议（OSPF/BGP/IS-IS）邻居状态，无路由协议邻居验证需求
基础配置: vlan_config: DUT1已创建VLAN 10，接口PORT1和PORT2均以Access方式加入VLAN 10; mirror_config: 在DUT1上配置本地镜像组1，源端口PORT1（双向），目的端口PORT2

    测试目标：
    验证ARP快速应答配置命令在VLAN视图下正确配置，并通过save force持久化
    后运行配置和启动配置均保持正确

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
        依赖conftest.py中的基础拓扑配置
        

AI_FingerPrint_UUID: 20260517-tHC2B7Og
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

    @classmethod
    def teardown_class(cls):
        """
        清理测试配置
        """
        # 关闭ARP快速应答功能并保存配置
        gl.DUT1.send(f'''
            system-view
            vlan 10
            undo arp fast-reply enable
            quit
            save force
            return
        ''')
        # 清理镜像组和VLAN
        gl.DUT1.send(f'''
            system-view
            undo mirroring-group 1
            undo vlan 10
            return
        ''')

    def test_step_1_config_arp_fast_reply(self):
        """
        配置ARP快速应答功能
        在DUT1上进入VLAN 10视图，执行arp fast-reply enable命令开启ARP快速应答功能
        """
        gl.DUT1.send(f'''
            system-view
            vlan 10
            arp fast-reply enable
            quit
            return
        ''')

        gl.DUT1.CheckCommand('验证ARP快速应答配置已生效',
            cmd='display current-configuration vlan 10',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_2_save_running_config(self):
        """
        保存运行配置到启动配置
        使用save force命令将当前运行配置保存到启动配置文件
        """
        gl.DUT1.send('save force')

        gl.DUT1.CheckCommand('验证配置已成功保存到启动配置文件',
            cmd='display saved-configuration | include arp',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_3_wait_config_write_complete(self):
        """
        等待配置写入完成
        等待5秒确保配置完整写入存储介质，等待完成后验证运行配置完整性
        """
        atf_wait('等待配置完整写入存储介质', 5)

        gl.DUT1.CheckCommand('验证等待后运行配置完整性',
            cmd='display current-configuration vlan 10',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_4_verify_running_config_persistence(self):
        """
        验证运行配置持久化
        验证save后VLAN 10的当前运行配置中仍包含arp fast-reply enable
        """
        gl.DUT1.send('display current-configuration vlan 10')

        gl.DUT1.CheckCommand('确认运行配置中ARP快速应答仍然存在',
            cmd='display current-configuration vlan 10',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)

    def test_step_5_verify_startup_config_persistence(self):
        """
        验证启动配置持久化
        检查启动配置文件，确认arp fast-reply enable已被写入启动配置
        """
        gl.DUT1.send('display saved-configuration | include arp')

        gl.DUT1.CheckCommand('确认启动配置中包含ARP快速应答',
            cmd='display saved-configuration | include arp',
            expect=['arp fast-reply enable'],
            is_strict=False,
            stop_max_attempt=3,
            wait_fixed=2)
