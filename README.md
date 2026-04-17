# RoundingScheduler

加权完成时间问题 (Weighted Completion Time Problem) 的舍入算法开源实现。

## 项目概述

本项目实现了基于线性规划松弛的随机舍入算法，用于求解加权完成时间最小的作业调度问题。该算法将LP松弛的实数解舍入为整数调度解，在理论上具有良好的近似保证。

## 算法原理

### 问题描述

给定：
- 作业集合 J = {1, 2, ..., n}
- 机器集合 M = {1, 2, ..., m}
- 处理时间 p[j][i]：作业 j 在机器 i 上的处理时间
- 权重 w[j]：作业 j 的权重

目标：在满足每台机器同一时刻只处理一个作业的约束下，找到一个调度方案，最小化加权完成时间 Σ w[j] × C[j]，其中 C[j] = start_time[j][i] + p[j][i] 表示作业 j 在机器 i 上的完成时间。

### 算法步骤

1. **构建网格系统**：定义网格点和基本窗口
2. **生成组群结构**：将矩形按机器和基本窗口分组
3. **SNC技巧**：
   - 单一组作业直接分配
   - 多组作业使用图匹配进行配对舍入
4. **构建调度表**：按θ升序排列调度

## 项目结构

```
RoundingScheduler/
├── rounding_algorithm/
│   ├── __init__.py          # 包初始化
│   ├── rounding.py          # 舍入算法核心实现
│   └── data_loader.py       # 数据加载模块
├── data/
│   └── samples/
│       ├── remote_sensing.json    # JSON格式示例数据
│       ├── remote_sensing.txt    # TXT格式示例数据
│       └── remote_sensing_weights.txt  # 权重文件
├── tests/
│   └── test_rounding.py     # 单元测试
├── README.md
└── requirements.txt
```

## 安装

```bash
pip install -r requirements.txt
```

## 快速开始

### 加载数据

```python
from rounding_algorithm import load_problem, RoundingScheduler

# 从JSON加载
data = load_problem('data/samples/remote_sensing.json')

# 从TXT加载
data = load_problem('data/samples/remote_sensing.txt', 
                    weights_path='data/samples/remote_sensing_weights.txt')
```

### 运行舍入算法

```python
import numpy as np
from rounding_algorithm import RoundingScheduler

# 假设 x_matrix 是通过LP松弛得到的解
scheduler = RoundingScheduler(alpha=0.3, beta=12.1)
weighted_time, load_variance = scheduler.round(
    x_matrix=x_matrix,
    jobs=data['jobs'],
    machines=data['machines'],
    processing_times=data['processing_times'],
    weights=data['weights']
)

print(f"加权完成时间: {weighted_time}")
print(f"负载方差: {load_variance}")
```

### 使用便捷函数

```python
from rounding_algorithm import solve

weighted_time, load_variance = solve(
    x_matrix=x_matrix,
    jobs=data['jobs'],
    machines=data['machines'],
    processing_times=data['processing_times'],
    weights=data['weights']
)
```

## 数据格式

### JSON格式

```json
{
  "machines": [1, 2, 3, 4],
  "jobs": [1, 2, 3, 4, 5, 6, 7],
  "weights": {
    "1": 1.0,
    "2": 1.0,
    "3": 1.0
  },
  "processing_times": {
    "1": {"1": 8, "2": 8, "3": 5, "4": 3},
    "2": {"1": 306, "2": 320, "3": 230, "4": 153}
  }
}
```

### TXT格式

处理时间文件 `data.txt`:
```
# Format: job_id machine_id processing_time
1 1 8
1 2 8
2 1 306
2 2 320
```

权重文件 `weights.txt`:
```
# Format: job_id weight
1 1.0
2 1.0
```

## 运行测试

```bash
python -m pytest tests/test_rounding.py -v
```

## 依赖

- Python 3.8+
- numpy >= 1.20.0
- networkx >= 2.6.0

## 算法参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| α | 0.3 | 时间膨胀参数 |
| β | 12.1 | 网格密度参数 |

## 致谢

本算法基于以下论文提出的舍入技巧：

[@PENG2025103588] PBR: An efficient rounding and branch-and-bound-based task offloading approach for Low Earth Orbit Satellite Edge Computing. *Journal of Systems Architecture*, 168: 103588, 2025. DOI: [10.1016/j.sysarc.2025.103588](https://doi.org/10.1016/j.sysarc.2025.103588)

**BibTeX引用：**

```bibtex
@article{PENG2025103588,
  title = {PBR: An efficient rounding and branch-and-bound-based task offloading approach for Low Earth Orbit Satellite Edge Computing},
  journal = {Journal of Systems Architecture},
  volume = {168},
  pages = {103588},
  year = {2025},
  issn = {1383-7621},
  doi = {https://doi.org/10.1016/j.sysarc.2025.103588},
  url = {https://www.sciencedirect.com/science/article/pii/S1383762125002607},
  author = {Qinglan Peng and Zhanyong Lu and Yong Jin and Xifeng Xu and Xin Peng and Jingbo Zhong and Chenlu Wu and Mengqi Yu}
}
```

## 许可

MIT License
