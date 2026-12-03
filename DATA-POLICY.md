# 数据边界

本仓库为 **private**，当前提交的配置与输出均为**演示数据**，不含真实账户、广告或客户数据。

## 已跟踪的演示快照

- `config/settings.json`（演示参数）
- `output/2026-11-04/schedule_scale.json`
- `demo/output/2026-11-02/`（actions / audit / daily_report / validation）

这些文件是被显式 `git add -f` 纳入的；`.gitignore` 仍保留通用忽略规则。

## 真实运营数据

后续真实数据必须放在以下被忽略的路径，禁止提交：

```text
input/real/
output/real/
config/settings.real.json
demo/private/
```

如果真实数据覆盖了已跟踪的演示文件，先执行：

```powershell
git rm --cached config/settings.json output/2026-11-04/schedule_scale.json
```

再按上面的路径写入，并确认 `git status` 不出现真实数据。

## 提交前检查

```powershell
git status --short
git check-ignore -v input/real/ output/real/ config/settings.real.json
```
