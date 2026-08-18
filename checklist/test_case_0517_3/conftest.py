"""
AI_FingerPrint_UUID: 20260517-AnZkO3RY
"""
from pytest import fixture
from pytest_atf import *
from pytest_atf.atf_globalvar import globalVar as gl
from atf_log.logger import decorator_for_user_log

# --------用户修改区 -------------------

# 执行层及使用拓扑文件名称
level = 3
topo = r'default.topox'

# 用于声明脚本共用的变量或方法，不能修改类名。
# 变量或方法都要定义为类属性，不要定义为实例属性。
class CVarsAndFuncs:
    pass

# 不能删除setup/teardown的装饰器
@atf_time_stats("ATFSetupTime")
@atf_adornment
def setup():
    gl.DUT1.send(f'''
        ctrl+z
        system-view
        vlan 10
        quit
        interface vlan-interface 10
        ip address 10.1.1.100 24
        undo shutdown
        quit
        interface {gl.DUT1.PORT1.intf}
        port link-mode bridge
        y
        port access vlan 10
        quit
        interface {gl.DUT1.PORT2.intf}
        port link-mode bridge
        y
        port access vlan 10
        quit
        return
    ''')
    pass

@atf_time_stats("ATFTeardownTime")
@atf_adornment
def teardown():
    gl.DUT1.send(f'''
        ctrl+z
        system-view
        undo vlan 10
        y
        quit
        interface {gl.DUT1.PORT1.intf}
        port link-mode route
        y
        ip address {gl.DUT1.PORT1.ip} {gl.DUT1.PORT1.mask}
        ipv6 address {gl.DUT1.PORT1.ip6} {gl.DUT1.PORT1.masklen6}
        quit
        interface {gl.DUT1.PORT2.intf}
        port link-mode route
        y
        ip address {gl.DUT1.PORT2.ip} {gl.DUT1.PORT2.mask}
        ipv6 address {gl.DUT1.PORT2.ip6} {gl.DUT1.PORT2.masklen6}
        quit
        return
    ''')
    pass

# ---------END-----------

@fixture(scope="package", autouse=True)
def my_fixture_setup_and_teardown():
    atf_topo_map(topo, level)
    try:
        setup()
        yield
    finally:
        teardown()
        atf_topo_unmap()


@fixture(scope="package")
def VarsAndFuncs():
    return CVarsAndFuncs
