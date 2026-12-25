# Tests

运行无第三方依赖的 CLI 冒烟测试：

```bash
python3 tests/test_cli.py
```

测试会在临时目录中创建一个图纸文件、证据图和旧格式问题记录，验证 manifest、规范化和校验脚本可以串联运行。它不会修改项目资料或生成模型文件。
