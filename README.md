# StudyPilot · 研习

带上自己的教材和题库，在 ChatGPT 或 WorkBuddy 中按考试日期排课、做题和复盘。基础版只需一个技能包。

**[下载 studypilot.zip](https://github.com/lanbery1988-a11y/StudyPilot/raw/refs/heads/main/studypilot.zip)** · [查看技能内容](studypilot/SKILL.md) · [虚构示例](example.json)

## 三步开始

1. 下载上方技能包，勿选择整个仓库的 ZIP。包中只有一个指令文件。建议先阅读内容。
2. [ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) 在插件的 Skills 页选择 Add → Upload。[WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market) 在技能页选择添加技能 → 上传技能。入口取决于客户端与账号权限。若没有上传入口，可将 SKILL.md 正文粘贴到新对话试用。
3. 在同一对话中提供有权使用的资料，再发送下面的请求。

> 用 StudyPilot 开始今日学习。我备考两科，距离考试还有 90 天，每天 30 分钟，周日休息。请先核对我提供的材料，安排本周任务，然后讲今天的第一个高频考点。交卷前不要公布答案。

复习时可说「今天只有 15 分钟，先复测猜对的题」。结束时保存进度摘要，下次对话带上它。技能本身不提供自动提醒、云同步或独立网页。模型可能出错，请对照原件核实。

## 可选的本地 MCP

支持 stdio 的客户端可使用 Python 3.10+ 标准库运行本地工具。ChatGPT 用户直接使用上面的技能即可，无需开放端口。下载完整仓库并解压，按实际路径在支持本地 MCP 的客户端配置以下命令。

```json
{"mcpServers":{"studypilot":{"command":"python3","args":["-B","/path/to/StudyPilot/server.py","/path/to/StudyPilot/example.json"]}}}
```

Windows 可把命令换成 Python 可执行文件的完整路径。重启服务后说「用 quiz 给我出一道虚构星历题」。交卷后调用 grade。运行 `python3 -B test.py` 可在仓库根目录自测。

| 工具 | 用法 |
| --- | --- |
| study_plan | 输入 start、exam、subjects、minutes、skip，日期为 YYYY-MM-DD。轮换科目并排除休息日期，最长 730 天 |
| quiz | 输入 subject、count。按真题考查年份数、近期覆盖排序，最多 100 题，固定排序会重复取题 |
| grade | 输入 day 和 responses，每项含 id、choices 数组和 guessed 布尔值。每题全对一分，未答传空数组。错题及猜对题列出第 3、7、21 天的日期 |

### 使用自己的资料

把 template.json 复制到仓库外的私人目录，参照 example.json 填写数组。每题需要唯一 id、科目 subject、考点 topic、来源 source、题干 question、选项对象 options 和答案数组 answer。kind 可用 past（真题，另需整数 year）、original（原创）或 demo（演示）。仅在自行核验后设置 verified 为 true。程序只校验结构与标记，不能鉴定真伪。修改配置的最后一个路径并重启服务。请勿将个人资料放进示例或提交到 GitHub。

本地工具只读指定 JSON，无网络请求，不写入成绩。工具结果会返回给调用客户端，客户端可能发送给其模型服务。请先核对平台隐私设置，勿提交敏感信息或无权分享的资料。评分工具可按题号查询答案，仅供自测。使用者自行承担所选平台的用量。

MIT 许可适用于仓库中的代码和示例。使用者另行提供的材料由其权利人保留权利。
