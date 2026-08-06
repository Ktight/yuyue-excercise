# PostgreSQL 备份与恢复验证手册

本手册只使用 D 盘路径。脚本不会把密码写入命令输出、备份文件名或清单。

## 创建备份

```powershell
$env:YUYUE_POSTGRES_PASSWORD = '<由部署负责人临时注入>'
& D:\yuyue\backend\scripts\backup_postgresql.ps1 `
  -Database yuyue `
  -OutputRoot D:\yuyue\backups\postgresql
```

脚本生成 PostgreSQL custom-format 备份与 SHA-256 清单，并用 `pg_restore --list` 做结构可读性检查。

## 独立恢复验证

```powershell
& D:\yuyue\backend\scripts\verify_postgresql_restore.ps1 `
  -BackupPath D:\yuyue\backups\postgresql\<backup>.dump
```

验证脚本只创建名称以 `yuyue_restore_verify_` 开头的临时数据库；恢复成功并确认存在 Django 迁移历史后删除该临时数据库。禁止把正式数据库名作为恢复目标。

## 仍需部署环境完成

- 冻结 RPO、RTO、保留周期和加密密钥负责人；
- 对生产备份开启异地复制和不可变保留；
- 保存定期恢复演练的执行日志、耗时、数据抽查和负责人签字；
- 对私有对象存储另行启用版本化、生命周期和恢复抽查。
