# Engine Statistics API 使用示例

**示例类别**: testmaster.hlapi.engine
**关联文档**: `/home/h16540/project/h16540/测试仪操作/HLAPI_协议接口/22_Engine.ke.md`

---

## ⚠️ 重要：返回值类型规则

### GetPortStats 返回值类型

| 参数情况 | 返回值类型 | 使用方式 | 示例 |
|---------|-----------|---------|------|
| **单个参数** | `list[int]` 或 `list[str]` | 使用 `[0]` 提取值 | `result[0]` |
| **多个参数** | `tuple` | 直接使用 | `value1, value2` |

### GetStreamStats 返回值类型

| 统计项数量 | 返回值类型 | 使用方式 | 示例 |
|----------|-----------|---------|------|
| **单个统计项** | `list[int]` 或 `list[str]` | 使用 `[0]` 提取值 | `result[0]` |
| **多个统计项** | `tuple` | 直接使用 | `value1, value2` |

---

## 示例1：GetPortStats - 获取单个统计项

```yaml
name: "端口统计 - 单个统计项"
description: "获取端口发送签名数，展示单个参数的正确用法"
```

```python
# 获取单个统计项（返回 [value]，必须使用 [0]）
tx_sig_result = engineobj3.GetPortStats('TxSignature')

if tx_sig_result:
    tx_sig = int(tx_sig_result[0])  # ← 必须使用 [0]
    print(f"Tx Signature: {tx_sig}")

    # 验证发送签名数大于0
    assert tx_sig > 0, f"发送签名数为0，预期 > 0"
```

---

## 示例2：GetPortStats - 获取多个统计项

```yaml
name: "端口统计 - 多个统计项"
description: "获取端口发送速率和帧数，展示多个参数的正确用法"
```

```python
# 获取多个统计项（返回元组，直接使用）
tx_rate, tx_frames = engineobj3.GetPortStats('TxSignatureRate', 'TxSigFrames')

print(f"Tx Rate: {tx_rate}, Tx Frames: {tx_frames}")  # ← 直接使用

# 验证发送速率和帧数
assert tx_rate > 0, f"发送速率为0，预期 > 0"
assert tx_frames > 0, f"发送帧数为0，预期 > 0"
```

---

## 示例3：GetStreamStats - 获取单个统计项

```yaml
name: "流量统计 - 单个统计项"
description: "获取指定流的发送速率，展示单个统计项的正确用法"
```

```python
# 获取单个统计项（返回 [value]，必须使用 [0]）
tx_rate_result = staEngine.GetStreamStats('stream1', 'TxSignatureRate')

if tx_rate_result:
    tx_rate = int(tx_rate_result[0])  # ← 必须使用 [0]
    print(f"Tx Rate: {tx_rate}")

    # 验证发送速率大于期望值
    expect_rate = 1000 * 0.1
    assert tx_rate > expect_rate, f"发送速率 {tx_rate} 低于期望值 {expect_rate}"
```

---

## 示例4：GetStreamStats - 获取多个统计项

```yaml
name: "流量统计 - 多个统计项"
description: "获取指定流的发送和接收统计，展示多个统计项的正确用法"
```

```python
# 获取多个统计项（返回元组，直接使用）
tx_rate, tx_frames = staEngine1.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
rx_rate, rx_frames = staEngine2.GetStreamStats('stream1', 'RxRateFrames', 'RxFrames')

print(f"Tx: {tx_frames} frames, Rx: {rx_frames} frames")  # ← 直接使用

# 验证流量转发
if tx_frames > 0 and rx_frames > 0:
    print("流量转发正常")

# 验证是否有丢包
if tx_frames > 0 and rx_frames != tx_frames:
    print(f'流量出现丢包! 发送报文数 {tx_frames}, 接收报文数 {rx_frames}')
    atf_logs(f'流量出现丢包!, 发出报文数{tx_frames}, 接收报文数{rx_frames}', 'error')
```

---

## 示例5：清除统计

```yaml
name: "清除端口统计"
description: "在测试前清除统计信息，避免上一个用例的残留数据干扰"
```

```python
# 每次测试前清除统计
res = engineobj3.CleanPortStats()
if res:
    print("Port stats cleared.")
```

---

## 常见错误

### ❌ 错误1：GetPortStats 单个参数时直接使用

```python
# 错误：单个参数返回 [value]，不能直接使用 int()
tx_sig = engineobj3.GetPortStats('TxSignature')
tx_sig_val = int(tx_sig)  # ← TypeError: int() argument must be a string, not 'list'

# 正确：使用 [0] 提取值
tx_sig = engineobj3.GetPortStats('TxSignature')
tx_sig_val = int(tx_sig[0])  # ← 正确
```

### ❌ 错误2：GetPortStats 多个参数时使用 [0]

```python
# 错误：多个参数返回元组，不能使用 [0]
tx_rate, tx_frames = engineobj3.GetPortStats('TxRate', 'TxFrames')
tx_frames_val = int(tx_frames[0])  # ← TypeError: 'int' object is not subscriptable

# 正确：直接使用
tx_rate, tx_frames = engineobj3.GetPortStats('TxRate', 'TxFrames')
tx_frames_val = int(tx_frames)  # ← 正确
```

### ❌ 错误3：GetStreamStats 多个统计项时使用 [0]

```python
# 错误：多个统计项返回元组，不能使用 [0]
tx_rate, tx_frames = staEngine.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
tx_frames_val = int(tx_frames[0])  # ← TypeError: 'int' object is not subscriptable

# 正确：直接使用
tx_rate, tx_frames = staEngine.GetStreamStats('stream1', 'TxRateFrames', 'TxFrames')
print(f"Tx: {tx_frames} frames")  # ← 正确
```

---

## 使用建议

1. **推荐使用 GetStreamStats 进行流量验证**
   - GetStreamStats 是流级统计，可以针对特定的 streamname 获取统计
   - 避免端口统计中包含的背景流量干扰

2. **每次测试前清除统计**
   - 在进入一个新的测试用例时，务必调用 `CleanPortStats()`
   - 避免上一个用例的残留数据干扰当前用例的断言

3. **合理利用 FilteredStream 参数**
   - 如果测试场景涉及复杂的过滤规则，使用 `GetPortStats(FilteredStream=1)`
   - 验证过滤器的实际效果，而不是手动计算差值

4. **异常处理**
   - 统计获取操作可能会因为硬件连接断开或驱动超时而失败
   - 应捕获返回值为 `False` 的情况，并记录错误日志
