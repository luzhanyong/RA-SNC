"""
数据加载模块

支持从JSON和TXT格式加载作业调度问题数据。

数据格式说明:
    - JSON: 包含 machines, jobs, weights, processing_times 的字典
    - TXT: 空格分隔的列，格式为 job_id machine_id processing_time，每行一个记录
           第一行格式: n_jobs n_machines
           权重文件: job_id weight (每行一个)

Author: Open Source Implementation
License: MIT
"""

import json
import csv
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional
import random


class DataLoader:
    """
    作业调度问题数据加载器
    
    支持格式:
        - JSON: 完整格式，包含作业、机器、权重、处理时间
        - TXT: 简化格式，处理时间矩阵
    """
    
    @staticmethod
    def load_json(file_path: str) -> Dict[str, Any]:
        """
        从JSON文件加载数据
        
        期望JSON格式:
        {
            "machines": [1, 2, 3, 4],
            "jobs": [1, 2, 3, 4, 5],
            "weights": {1: 1, 2: 1, 3: 1, 4: 1, 5: 1},
            "processing_times": {
                1: {1: 8, 2: 8, 3: 5, 4: 3},
                2: {1: 306, 2: 320, 3: 230, 4: 153},
                ...
            }
        }
        
        Args:
            file_path: JSON文件路径
            
        Returns:
            包含问题数据的字典
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 验证必需字段并转换键类型（JSON中键可能为字符串）
        required_fields = ['machines', 'jobs', 'weights', 'processing_times']
        for field in required_fields:
            if field not in data:
                raise ValueError(f"JSON文件中缺少必需字段: {field}")
        
        # 转换处理时间字典的键为整数
        processing_times = {}
        for k, v in data['processing_times'].items():
            job_key = int(k) if isinstance(k, str) else k
            processing_times[job_key] = {}
            for mk, mv in v.items():
                machine_key = int(mk) if isinstance(mk, str) else mk
                processing_times[job_key][machine_key] = float(mv)
        
        # 转换权重字典的键为整数
        weights = {}
        for k, v in data['weights'].items():
            weights[int(k) if isinstance(k, str) else k] = float(v)
        
        # 转换作业和机器列表为整数
        machines = [int(m) if isinstance(m, str) else m for m in data['machines']]
        jobs = [int(j) if isinstance(j, str) else j for j in data['jobs']]
        
        return {
            'machines': machines,
            'jobs': jobs,
            'weights': weights,
            'processing_times': processing_times
        }
    
    @staticmethod
    def load_txt(file_path: str, weights_path: Optional[str] = None,
                 delimiter: str = ' ', has_header: bool = True) -> Dict[str, Any]:
        """
        从TXT文件加载数据
        
        TXT格式 (processing_times):
        # 可选的头部行: job_id machine_id processing_time
        1 1 8
        1 2 8
        1 3 5
        1 4 3
        2 1 306
        ...
        
        权重文件格式 (可选):
        1 1
        2 1
        3 1
        ...
        
        Args:
            file_path: 处理时间文件路径
            weights_path: 权重文件路径（可选）
            delimiter: 分隔符，默认空格
            has_header: 文件是否包含表头
            
        Returns:
            包含问题数据的字典
        """
        jobs = set()
        machines = set()
        processing_times: Dict[int, Dict[int, float]] = {}
        
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # 跳过表头
        start_idx = 1 if has_header else 0
        
        for line in lines[start_idx:]:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            
            parts = line.split(delimiter)
            if len(parts) >= 3:
                job_id = int(parts[0])
                machine_id = int(parts[1])
                proc_time = float(parts[2])
                
                jobs.add(job_id)
                machines.add(machine_id)
                
                if job_id not in processing_times:
                    processing_times[job_id] = {}
                processing_times[job_id][machine_id] = proc_time
        
        # 如果没有提供权重文件，生成默认权重
        weights: Dict[int, float] = {}
        if weights_path and Path(weights_path).exists():
            with open(weights_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    parts = line.split(delimiter)
                    if len(parts) >= 2:
                        job_id = int(parts[0])
                        weight = float(parts[1])
                        weights[job_id] = weight
        else:
            # 默认权重为1
            for job in jobs:
                weights[job] = 1.0
        
        return {
            'machines': sorted(list(machines)),
            'jobs': sorted(list(jobs)),
            'weights': weights,
            'processing_times': processing_times
        }
    
    @staticmethod
    def save_json(data: Dict[str, Any], file_path: str) -> None:
        """
        将数据保存为JSON格式
        
        Args:
            data: 问题数据字典
            file_path: 输出文件路径
        """
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    @staticmethod
    def save_txt(data: Dict[str, Any], file_path: str,
                 weights_path: Optional[str] = None,
                 delimiter: str = ' ') -> None:
        """
        将数据保存为TXT格式
        
        Args:
            data: 问题数据字典
            file_path: 处理时间输出文件路径
            weights_path: 权重输出文件路径（可选）
            delimiter: 分隔符
        """
        machines = data['machines']
        jobs = data['jobs']
        processing_times = data['processing_times']
        weights = data['weights']
        
        # 写入处理时间
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"# Job Scheduling Problem Data\n")
            f.write(f"# Format: job_id machine_id processing_time\n")
            f.write(f"# {len(jobs)} jobs, {len(machines)} machines\n")
            f.write(f"job_id{delimiter}machine_id{delimiter}processing_time\n")
            
            for job in jobs:
                for machine in machines:
                    if machine in processing_times.get(job, {}):
                        proc_time = processing_times[job][machine]
                        f.write(f"{job}{delimiter}{machine}{delimiter}{proc_time}\n")
        
        # 写入权重（可选）
        if weights_path:
            with open(weights_path, 'w', encoding='utf-8') as f:
                f.write(f"# Job Weights\n")
                f.write(f"# Format: job_id weight\n")
                for job in jobs:
                    weight = weights.get(job, 1.0)
                    f.write(f"{job}{delimiter}{weight}\n")


class SampleDataGenerator:
    """
    示例数据生成器
    
    生成符合作业调度问题格式的测试数据
    """
    
    @staticmethod
    def generate_random(n_jobs: int = 10, n_machines: int = 4,
                        min_proc_time: float = 1.0, max_proc_time: float = 100.0,
                        min_weight: float = 1.0, max_weight: float = 5.0,
                        seed: Optional[int] = None) -> Dict[str, Any]:
        """
        生成随机测试数据
        
        Args:
            n_jobs: 作业数量
            n_machines: 机器数量
            min_proc_time: 最小处理时间
            max_proc_time: 最大处理时间
            min_weight: 最小权重
            max_weight: 最大权重
            seed: 随机种子
            
        Returns:
            问题数据字典
        """
        if seed is not None:
            random.seed(seed)
        
        machines = list(range(1, n_machines + 1))
        jobs = list(range(1, n_jobs + 1))
        
        weights = {j: random.uniform(min_weight, max_weight) for j in jobs}
        processing_times = {
            j: {m: random.uniform(min_proc_time, max_proc_time) for m in machines}
            for j in jobs
        }
        
        return {
            'machines': machines,
            'jobs': jobs,
            'weights': weights,
            'processing_times': processing_times
        }
    
    @staticmethod
    def generate_remote_sensing(n_jobs: int = 10, n_machines: int = 4) -> Dict[str, Any]:
        """
        生成遥感场景测试数据
        
        基于实际遥感数据特征的模拟数据
        
        Args:
            n_jobs: 作业数量
            n_machines: 机器数量
            
        Returns:
            问题数据字典
        """
        # 遥感场景的典型处理时间 (毫秒)
        typical_times = {
            1: [8, 8, 5, 3],      # 图像预处理
            2: [306, 320, 230, 153],  # 目标检测
            3: [75, 78, 42, 37],   # 变化检测
            4: [117, 68, 36, 32],  # 图像分类
            5: [117, 122, 66, 58], # 特征提取
            6: [119, 124, 66, 60], # 图像融合
            7: [313, 326, 175, 156] # 图像重建
        }
        
        job_types = list(typical_times.keys())
        machines = list(range(1, n_machines + 1))
        
        # 随机选择作业类型并生成处理时间
        jobs = list(range(1, n_jobs + 1))
        weights = {j: 1.0 for j in jobs}
        processing_times = {j: {} for j in jobs}
        
        for j in jobs:
            job_type = random.choice(job_types)
            base_times = typical_times[job_type][:n_machines]
            for idx, m in enumerate(machines):
                processing_times[j][m] = base_times[idx]
        
        return {
            'machines': machines,
            'jobs': jobs,
            'weights': weights,
            'processing_times': processing_times
        }


def load_problem(file_path: str, weights_path: Optional[str] = None) -> Dict[str, Any]:
    """
    便捷函数：根据文件扩展名自动加载数据
    
    Args:
        file_path: 数据文件路径
        weights_path: 权重文件路径（可选）
        
    Returns:
        问题数据字典
    """
    path = Path(file_path)
    suffix = path.suffix.lower()
    
    if suffix == '.json':
        return DataLoader.load_json(file_path)
    elif suffix in ['.txt', '.dat', '.csv']:
        return DataLoader.load_txt(file_path, weights_path)
    else:
        raise ValueError(f"不支持的文件格式: {suffix}")


if __name__ == '__main__':
    # 测试数据加载
    print("Data Loader Module")
    print("支持的格式: JSON, TXT")
    
    # 生成示例数据
    data = SampleDataGenerator.generate_remote_sensing(n_jobs=5, n_machines=4)
    print(f"\n生成数据: {len(data['jobs'])} 作业, {len(data['machines'])} 机器")
    print(f"权重: {data['weights']}")
