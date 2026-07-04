
## 🚀 还在为邀请码发愁吗？一键部署Co-Sight，快速构建属于您自己的Manus系统！

[![简体中文](https://img.shields.io/badge/简体中文-点击查看-orange)](README-zh.md)
[![arXiv](https://img.shields.io/badge/arXiv-2510.21557-b31b1b)](https://arxiv.org/abs/2510.21557)

自Manus发布以来，一些闭源平台虽然拥有优秀的用户体验和商业支持，但仍面临成本高、访问受限、私有化部署困难等问题。开源框架虽然具有较高的灵活性和透明度，但在功能完整性、风格丰富性、稳定性等方面稍有欠缺。

**Co-Sight** 致力于在成本、质量、稳定性和易用性之间取得最佳平衡。它支持低成本大型模型生成堪比Claude模型的高质量、精美报告，并且可以灵活部署在私有环境中，帮助企业和个人快速构建自己的类Manus系统。

## 🔍Sample 演示

|场景| 示例链接 |效果预览 |
|-----------------------|-------------------------------------------------------------------------------|-------------------------------------------------|
| **行业研究** | 【中兴通讯分析报告】(https://www.youtube.com/watch?v=SNd8kYPxr3s) | ![](资产/Pasted_image_20250501015026.png) |
| **个人生活** | 【2025五一上海旅游指南】(https://www.youtube.com/watch?v=IkAGq0e1Lio&feature=youtu.be) | <br>![](assets/Pasted_image_20250501015117.png) |
| **热点新闻** | 【特朗普关税政策全球影响分析】(https://www.youtube.com/watch?v=19-BmlHuG_E) | ![](资产/Pasted_image_20250501015617.png) |
| **...** |                                                                               |                                                 |

**欢迎您在实验室贡献更多示例，丰富我们的案例库！**

GitHub地址：[https://github.com/Co-Sight-Series/Co-Sight-Lab](https://github.com/Co-Sight-Series/Co-Sight-Lab)

## 🛠Installation 指南

1. **下载项目**：您可以选择以下方式之一将项目下载到本地计算机：
   
**1.使用 Git 克隆**
   访问 https://github.com/ZTE-AICloud/Co-Sight ，点击绿色“代码”按钮，

   ```bash
   # 1. Select HTTP protocol
   git clone https://github.com/ZTE-AICloud/Co-Sight.git
   
   # 2. Select SSH
   git clone git@github.com:ZTE-AICloud/Co-Sight.git
   
   cd Co-Sight
   ```

**2.下载 zip 文件**
   访问 https://github.com/ZTE-AICloud/Co-Sight ，点击绿色“Code”按钮，选择“Download ZIP”，下载并解压进入项目目录。

2. **准备环境**：python版本>=3.11
  
3. **安装依赖**： 在项目目录下运行以下命令安装依赖：
```shell
pip install -r requirements.txt
```

## ⚙️配置

1. **复制模板`.env_template`并生成`.env`**（文档已加入`.gitignore`，安全存储私密信息）：
2. **编辑** `.env` **配置核心参数**：
	1、大模型配置：配置对应的大模型地址、模型名称、API-KEY等，进一步（可选）配置计划、执行、工具、多模态模型；
	2、搜索引擎配置（可选）：配置相关搜索引擎的API-KEY；
		1.谷歌搜索申请方式：https://developers.google.com/custom-search/v1/overview?hl=zh-cn#api_key
		   ![](资产/Pasted_image_20250916105315.png)	
		2. 立即搜索申请方式：https://app.tavily.com/home
		   ![](资产/Pasted_image_20250502115315.png)
3. **配置MCP工具**
```python
# 在工程根路径下的config/mcp_server_config.json按需配置如下信息,支持配置多个
[
  {
    "skill_name": "MCP技能名称",
    "skill_type": "local_mcp",
    "display_name_zh": "MCP工具中文名称",
    "display_name_en": "MCP工具英文名称",
    "description_zh": "MCP工具中文描述",
    "description_en": "MCP工具中文描述",
    "mcp_server_config": {
      "command": "python",
      "args": [
        "mcp_server.py"
      ]
    }
  }
]
```
		  
## ▶️ Quick Start

1. **启动服务**：cosight_server/deep_research/main.py
![](./assets/Pasted_image_20250430225822.png)
2. **打开浏览器并访问**
`http://localhost:7788/cosight/`
3. **在输入框中输入您的第一个任务，体验智能科研引擎的强大！**

![](资产/Pasted_image_20250501020936.png)


## 🐳 Use Docker

1.下载docker离线镜像
https://github.com/ZTE-AICloud/Co-Sight/releases/download/v0.0.1/co-sight-v001.tar

2.启动docker镜像
```shell
# load an offline image
docker load -i co-sight-v001.tar
# start the docker container
docker run -d -p 7788:7788 co-sight
# copy the configured .env file into the container (the model and search engine will be configured in a Co-Sight interface)
docker cp .env ac39023b3b3fdc3245ec1cc0293afb6b0a5efd4675ee79535ed6663c3e2a2558:/home/Co-Sight
# Restart the image to take effect environment variables
docker restart ac39023b3b3fdc3245ec1cc0293afb6b0a5efd4675ee79535ed6663c3e2a2558
```

3. **打开浏览器并访问**
`http://localhost:7788/cosight/`

## 📣 资源要求
- **CPU**：4 核  
- **内存**：4GB  
- **磁盘**：1GB  
  - 依赖项：400MB  
  - 项目文件：50MB  
  - 最小所需磁盘空间：500MB  
  - 推荐磁盘空间：1GB

此配置可确保基本的系统操作和成功的依赖项安装以实现稳定的性能。

## 🤝 贡献指南

非常欢迎 PR 和问题！如果您有任何想法或建议：

- 提交问题描述您的想法和问题
  
- 发起 PR：改进文档、添加示例或完善功能。
  

我们共同让 Co Sight 智能机身变得更加强大。

## 📄 Paper

如果您在研究中使用 Co-Sight，请引用我们的论文：

```bibtex
@article{zhang2025cosight,
  title={Co-Sight: Enhancing LLM-Based Agents via Conflict-Aware Meta-Verification and Trustworthy Reasoning with Structured Facts},
  author={Zhang, Hongwei and Lu, Ji and Jiang, Shiqing and Zhu, Chenxiang and Xie, Li and Zhong, Chen and Chen, Haoran and Zhu, Yurui and Du, Yongsheng and Gao, Yanqin and Huang, Lingjun and Wang, Baoli and Tan, Fang and Zou, Peng},
  journal={arXiv preprint arXiv:2510.21557},
  year={2025},
  url={https://arxiv.org/abs/2510.21557}
}
```

Paper: https://arxiv.org/abs/2510.21557