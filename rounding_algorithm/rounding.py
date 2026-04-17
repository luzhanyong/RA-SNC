"""
加权完成时间问题的舍入算法 (Rounding Algorithm for Weighted Completion Time Problem)

基于线性规划松弛的随机舍入算法，将实数解舍入为整数调度解。

算法概述：
1. 构建网格系统和基本窗口
2. 定义组群结构 (Group Structure)
3. 应用SNC (Shortest Processing Time rule for Non-dominant jobs and Certain groups) 技巧：
   - 单一组作业直接分配
   - 多组作业使用图匹配进行配对舍入
4. 构建调度表并计算加权完成时间

Author: Open Source Implementation
License: MIT
"""

import random
import math
import networkx as nx
from dataclasses import dataclass
from typing import Dict, List, Set, Tuple, Optional, Any


@dataclass
class Rectangle:
    """矩形对象，表示LP松弛解中的一个非零元素 x[i,j,s]"""
    machine: int          # 机器索引 i
    job: int               # 作业索引 j  
    start_time: int       # 开始时间 s
    height: float         # 高度，即x[i,j,s]的值
    processing_time: float # 处理时间 p[j][i]
    base_window: int = 0   # 所属基本窗口，0表示不属于任何基本窗口
    
    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Rectangle):
            return False
        return (self.machine == other.machine and 
                self.job == other.job and 
                self.start_time == other.start_time)
    
    def __hash__(self) -> int:
        return hash((self.machine, self.job, self.start_time))
    
    @property
    def end_time(self) -> float:
        return self.start_time + self.processing_time
    
    def __str__(self) -> str:
        return (f"Rectangle(job={self.job}, machine={self.machine}, "
                f"time=[{self.start_time}, {self.end_time:.2f}], "
                f"height={self.height:.4f}, window={self.base_window})")


@dataclass
class Group:
    """组对象，一个机器上的一个基本窗口为一组，不在基本窗口的作业为一组"""
    base_window: int   # 基本窗口标识，0表示不在基本窗口
    machine: int       # 机器编号
    job: int           # 作业编号（对于非基本窗口的组）
    members: Set[Rectangle] = None
    
    def __post_init__(self):
        if self.members is None:
            self.members = set()
    
    def add_member(self, rectangle: Rectangle) -> None:
        self.members.add(rectangle)
    
    def __eq__(self, other: Any) -> bool:
        if not isinstance(other, Group):
            return False
        return (self.base_window == other.base_window and 
                self.machine == other.machine and 
                self.job == other.job)
    
    def __hash__(self) -> int:
        return hash((self.base_window, self.machine, self.job))
    
    def __str__(self) -> str:
        if self.base_window != 0:
            return f"Group(machine={self.machine}, window={self.base_window})"
        return f"Group(machine={self.machine}, job={self.job})"


class RoundingScheduler:
    """
    加权完成时间问题的舍入算法调度器
    
    Attributes:
        alpha: 参数α，控制时间膨胀因子
        beta: 参数β，控制网格密度
        grid_points: 网格点列表
        shifting_params: 位移参数字典
    """
    
    def __init__(self, alpha: float = 0.3, beta: float = 12.1):
        """
        初始化舍入算法调度器
        
        Args:
            alpha: 时间膨胀参数，默认0.3
            beta: 网格密度参数，默认12.1
        """
        self.alpha = alpha
        self.beta = beta
        self.grid_points: List[float] = []
        self.shifting_params: Dict[int, Dict[int, float]] = {}
        self.max_time: float = 0
        
    def generate_c(self) -> float:
        """
        生成参数ρ，服从 lnρ 在 [0, ln(1+β)) 的均匀分布
        
        Returns:
            随机生成的参数ρ ∈ [1, 1+β)
        """
        lnc = random.uniform(0, math.log(1 + self.beta))
        c = math.exp(lnc)
        return max(1.0, min(c, 1 + self.beta - 1e-9))
    
    def generate_grid_points(self, c: float, max_time: float) -> List[float]:
        """
        生成网格点，用于定义基本窗口
        
        网格点公式：gp_k = ρ * (1+β)^k
        
        Args:
            c: 参数ρ
            max_time: 最大时间范围
            
        Returns:
            网格点列表
        """
        grid_points = []
        k = 1
        scale = 10  # 时间缩放因子，与数据格式相关
        
        while True:
            point = c * (1 + self.beta) ** k
            if point > max_time * scale:
                break
            grid_points.append(point)
            k += 1
            
        return grid_points
    
    def generate_shifting_params(self, processing_times: Dict[int, Dict[int, float]]) -> Dict[int, Dict[int, float]]:
        """
        为每对作业-机器生成位移参数tij ∈ [0, pij)
        
        Args:
            processing_times: 处理时间字典 p[j][i]
            
        Returns:
            位移参数字典
        """
        shifting_params = {}
        for job, machine_times in processing_times.items():
            shifting_params[job] = {}
            for machine, pji in machine_times.items():
                tij = random.uniform(0, pji)
                shifting_params[job][machine] = tij
        return shifting_params
    
    def generate_rectangles(self, x_matrix, processing_times: Dict[int, Dict[int, float]]) -> Set[Rectangle]:
        """
        从LP解的三维矩阵生成矩形集合
        
        Args:
            x_matrix: LP松弛解的三维数组，形状为 (machines, jobs, time_slots)
            processing_times: 处理时间字典
            
        Returns:
            矩形对象集合
        """
        rectangles = set()
        shape = x_matrix.shape
        # x_matrix 使用0-based索引，jobs和machines使用1-based索引
        # 这里i_idx和j_idx对应jobs和machines列表中的位置
        
        for i_idx in range(shape[0]):
            for j_idx in range(shape[1]):
                for s in range(shape[2]):
                    if x_matrix[i_idx, j_idx, s] > 0:
                        # 从索引映射到实际的machine和job编号
                        machine = i_idx + 1
                        job = j_idx + 1
                        rect = Rectangle(
                            machine=machine,
                            job=job,
                            start_time=s,
                            height=x_matrix[i_idx, j_idx, s],
                            processing_time=processing_times[job][machine]
                        )
                        rectangles.add(rect)
                        
        return rectangles
    
    def find_base_window(self, rectangle: Rectangle, grid_points: List[float], 
                         shifting_params: Dict[int, Dict[int, float]]) -> int:
        """
        判断矩形属于哪个基本窗口
        
        基本窗口定义：对于矩形 [s, s+tij)，若存在网格点 g_k 使得：
        s ≤ g_{k-1} < s + tij ≤ g_k
        
        Args:
            rectangle: 矩形对象
            grid_points: 网格点列表
            shifting_params: 位移参数字典
            
        Returns:
            基本窗口编号（1开始），0表示不属于任何基本窗口
        """
        scale = 10  # 时间缩放因子
        
        rect_start = rectangle.start_time * scale
        rect_end = rect_start + shifting_params[rectangle.job][rectangle.machine] * scale
        
        for k in range(len(grid_points) - 1):
            g_lower = grid_points[k]
            g_upper = grid_points[k + 1]
            
            if rect_start <= g_lower < rect_end <= g_upper:
                return k + 2  # 窗口编号从2开始
        
        return 0  # 不属于任何基本窗口
    
    def generate_groups(self, rectangles: Set[Rectangle]) -> Tuple[Set[Group], Set[Group]]:
        """
        根据矩形集合生成组群
        
        规则：
        - 同一机器上同一基本窗口的矩形归为一组
        - 同一机器上同一作业的不在基本窗口的矩形归为一组
        
        Args:
            rectangles: 矩形集合
            
        Returns:
            (组集合, 组详细记录集合)
        """
        group_set = set()
        group_records: Dict[Tuple[int, int, int], Group] = {}
        
        for rect in rectangles:
            key = (rect.machine, rect.base_window, 
                   rect.job if rect.base_window == 0 else 0)
            
            if key not in group_records:
                group = Group(
                    base_window=rect.base_window,
                    machine=rect.machine,
                    job=rect.job if rect.base_window == 0 else 0
                )
                group_records[key] = group
                group_set.add(group)
            else:
                group = group_records[key]
                
            group.add_member(rect)
            
        return group_set, set(group_records.values())
    
    def calculate_yuj(self, group: Group, job: int, group_records: Set[Group]) -> float:
        """
        计算组u中作业j的分数概率 y_uj
        
        y_uj = 组u中所有关于作业j的矩形高度之和
        
        Args:
            group: 组对象
            job: 作业编号
            group_records: 组详细记录集合
            
        Returns:
            分数概率值
        """
        for g in group_records:
            if (g.machine == group.machine and 
                g.base_window == group.base_window and 
                g.job == group.job):
                return sum(r.height for r in g.members if r.job == job)
        return 0.0
    
    def generate_anchor_rectangles(self, group_records: Set[Group]) -> Set[Group]:
        """
        为每个组选择一个锚点矩形
        
        每个组内每个作业选择高度最大的矩形作为锚点矩形
        
        Args:
            group_records: 组详细记录集合
            
        Returns:
            包含锚点矩形的新组集合
        """
        anchor_groups = set()
        
        for group in group_records:
            max_rectangles: Dict[int, Rectangle] = {}
            
            for rect in group.members:
                current_max = max_rectangles.get(rect.job)
                if current_max is None or rect.height > current_max.height:
                    max_rectangles[rect.job] = rect
            
            anchor_group = Group(
                base_window=group.base_window,
                machine=group.machine,
                job=group.job
            )
            for rect in max_rectangles.values():
                anchor_group.add_member(rect)
            anchor_groups.add(anchor_group)
            
        return anchor_groups
    
    def find_job_groups(self, job: int, groups: Set[Group]) -> List[Group]:
        """找到作业所属的所有组"""
        return [g for g in groups if any(r.job == job for r in g.members)]
    
    def classify_jobs(self, jobs: List[int], anchor_groups: Set[Group]) -> Tuple[List[int], List[int]]:
        """
        将作业分类为单一组作业和多组作业
        
        Args:
            jobs: 作业列表
            anchor_groups: 锚点组集合
            
        Returns:
            (单一组作业列表, 多组作业列表)
        """
        single_jobs = []
        multi_jobs = []
        
        for job in jobs:
            job_groups = self.find_job_groups(job, anchor_groups)
            if len(job_groups) == 1:
                single_jobs.append(job)
            else:
                multi_jobs.append(job)
                
        return single_jobs, multi_jobs
    
    def pair_edges(self, graph: nx.MultiGraph) -> nx.Graph:
        """
        对图中的边进行随机配对
        
        配对策略：只处理作业节点的边，将作业与组配对
        
        Args:
            graph: 多重图
            
        Returns:
            配对后的简单图
        """
        paired_graph = nx.Graph()
        job_nodes = {n for n in graph.nodes() if isinstance(n, int) and n <= max(graph.nodes())}
        
        # 只处理作业节点
        for job in job_nodes:
            edges = list(graph.edges(job))
            random.shuffle(edges)
            
            # 配对作业节点的边
            for i in range(0, len(edges), 2):
                if i + 1 < len(edges):
                    group1 = edges[i][1]
                    group2 = edges[i + 1][1]
                    # 创建 u-j-u'-j' 的配对结构
                    paired_graph.add_node(group1)
                    paired_graph.add_node(group2)
                    paired_graph.add_edge(group1, job)
                    paired_graph.add_edge(group2, job)
                    
        return paired_graph
    
    def break_into_segments(self, graph: nx.Graph) -> List[Set]:
        """将图分解为连通分量（段）"""
        return list(nx.connected_components(graph))
    
    def rounding_along_segments(self, segments: List[Set], 
                                 candidate_graph: nx.MultiGraph,
                                 group_list: List[Group],
                                 job_nodes: Set[int]) -> Dict[int, Group]:
        """
        沿段进行舍入
        
        对于每个段，随机为作业选择一个候选组
        
        Args:
            segments: 连通分量列表
            candidate_graph: 候选边图
            group_list: 组列表
            job_nodes: 作业节点集合
            
        Returns:
            作业到组的映射字典
        """
        assignment: Dict[int, Group] = {}
        
        for segment in segments:
            for node in segment:
                # 只处理作业节点
                if node in job_nodes:
                    # 过滤出组节点（不在job_nodes中的节点）
                    group_neighbors = [n for n in candidate_graph.adj[node] 
                                       if n not in job_nodes]
                    if group_neighbors:
                        chosen_group_idx = random.choice(group_neighbors)
                        assignment[node] = self._get_group_by_index(
                            chosen_group_idx, group_list
                        )
                        
        return assignment
    
    def _get_group_by_index(self, idx: int, group_list: List[Group]) -> Group:
        """根据索引获取组"""
        if 0 <= idx < len(group_list):
            return group_list[idx]
        return group_list[0]
    
    def is_dominated(self, job: int, assignment: Dict[int, Group], 
                     anchor_groups: Set[Group]) -> bool:
        """
        判断机器是否支配作业j
        
        支配条件：组内作业j的xijs总高度 > 1/2
        
        Args:
            job: 作业编号
            assignment: 作业分配映射
            anchor_groups: 锚点组集合
            
        Returns:
            是否被支配
        """
        group = assignment[job]
        for g in anchor_groups:
            if (g.machine == group.machine and 
                g.base_window == group.base_window and 
                g.job == group.job):
                yuj = sum(r.height for r in g.members if r.job == job)
                return yuj > 0.5
        return False
    
    def compute_theta(self, job: int, assignment: Dict[int, Group],
                      anchor_groups: Set[Group]) -> float:
        """
        计算作业j的调度时间 θj
        
        Args:
            job: 作业编号
            assignment: 作业分配映射
            anchor_groups: 锚点组集合
            
        Returns:
            调度时间 θj
        """
        group = assignment[job]
        rect = self._find_anchor_rectangle(job, group, anchor_groups)
        
        base_time = (1 + self.alpha) * rect.start_time
        proc_time = self.shifting_params[job][group.machine]
        
        if self.is_dominated(job, assignment, anchor_groups):
            return base_time + proc_time + 0.2 * rect.processing_time
        return base_time + proc_time
    
    def _find_anchor_rectangle(self, job: int, group: Group, 
                               anchor_groups: Set[Group]) -> Optional[Rectangle]:
        """找到作业在组中的锚点矩形"""
        for g in anchor_groups:
            if (g.machine == group.machine and 
                g.base_window == group.base_window and 
                g.job == group.job):
                for rect in g.members:
                    if rect.job == job:
                        return rect
        return None
    
    def round(self, x_matrix, jobs: List[int], machines: List[int],
              processing_times: Dict[int, Dict[int, float]],
              weights: Dict[int, float]) -> Tuple[float, float]:
        """
        主舍入函数：将LP实数解舍入为整数调度解
        
        Args:
            x_matrix: LP松弛解的三维数组
            jobs: 作业列表
            machines: 机器列表
            processing_times: 处理时间字典 p[j][i]
            weights: 作业权重字典 w[j]
            
        Returns:
            (加权完成时间, 负载方差)
        """
        # 步骤1: 生成参数和网格系统
        c = self.generate_c()
        
        # 计算最大时间
        self.max_time = max(
            sum(processing_times[j][i] for j in jobs)
            for i in machines
        )
        
        self.grid_points = self.generate_grid_points(c, self.max_time)
        self.shifting_params = self.generate_shifting_params(processing_times)
        
        # 生成矩形集合
        rectangles = self.generate_rectangles(x_matrix, processing_times)
        
        # 为每个矩形分配基本窗口
        for rect in rectangles:
            rect.base_window = self.find_base_window(
                rect, self.grid_points, self.shifting_params
            )
        
        # 步骤2: 生成组群
        _, group_records = self.generate_groups(rectangles)
        anchor_groups = self.generate_anchor_rectangles(group_records)
        group_list = list(anchor_groups)
        
        # 分类作业
        single_jobs, multi_jobs = self.classify_jobs(jobs, anchor_groups)
        
        # 单一组作业直接分配
        single_assignment: Dict[int, Group] = {}
        for job in single_jobs:
            job_groups = self.find_job_groups(job, anchor_groups)
            if job_groups:
                single_assignment[job] = job_groups[0]
        
        # 多组作业使用SNC技巧
        multi_assignment = self._snc_rounding(multi_jobs, anchor_groups, group_list)
        
        # 合并分配结果
        final_assignment = {**single_assignment, **multi_assignment}
        
        # 步骤3: 构建调度表
        schedule = self.build_schedule(
            final_assignment, anchor_groups, jobs, machines, processing_times
        )
        
        # 计算加权完成时间和负载方差
        weighted_time, load_variance = self.calculate_metrics(
            schedule, weights, machines
        )
        
        return weighted_time, load_variance
    
    def _snc_rounding(self, jobs: List[int], anchor_groups: Set[Group],
                      group_list: List[Group]) -> Dict[int, Group]:
        """
        SNC舍入技巧：处理多组作业
        
        步骤：
        1. 为每个作业选择两个概率最高的候选组
        2. 构建候选图
        3. 边配对
        4. 分解为段
        5. 沿段舍入
        
        Args:
            jobs: 多组作业列表
            anchor_groups: 锚点组集合
            group_list: 组列表
            
        Returns:
            作业分配映射
        """
        if not jobs:
            return {}
        
        # 构建候选图
        candidate_graph = nx.MultiGraph()
        for group_idx in range(len(group_list)):
            candidate_graph.add_node(group_idx)
        for job in jobs:
            candidate_graph.add_node(job)
        
        for job in jobs:
            job_groups = self.find_job_groups(job, anchor_groups)
            if len(job_groups) >= 2:
                # 按概率排序
                sorted_groups = sorted(
                    job_groups,
                    key=lambda g: self.calculate_yuj(g, job, anchor_groups),
                    reverse=True
                )
                # 选择概率最高的两个组
                idx0 = self._get_group_index(sorted_groups[0], group_list)
                idx1 = self._get_group_index(sorted_groups[1], group_list)
                candidate_graph.add_edge(idx0, job)
                candidate_graph.add_edge(idx1, job)
        
        # 配对
        paired_graph = self.pair_edges(candidate_graph)
        
        # 分解为段
        segments = self.break_into_segments(paired_graph)
        
        # 作业节点集合
        job_nodes = set(jobs)
        
        # 沿段舍入
        return self.rounding_along_segments(segments, candidate_graph, group_list, job_nodes)
    
    def _get_group_index(self, group: Group, group_list: List[Group]) -> int:
        """获取组在列表中的索引"""
        for i, g in enumerate(group_list):
            if g == group:
                return i
        return 0
    
    def build_schedule(self, assignment: Dict[int, Group],
                       anchor_groups: Set[Group],
                       jobs: List[int], machines: List[int],
                       processing_times: Dict[int, Dict[int, float]]) -> Dict[int, List[Tuple[int, float]]]:
        """
        构建调度表
        
        Args:
            assignment: 作业分配映射
            anchor_groups: 锚点组集合
            jobs: 作业列表
            machines: 机器列表
            processing_times: 处理时间字典
            
        Returns:
            每台机器的调度序列 [(job, processing_time), ...]
        """
        schedule: Dict[int, List[Tuple[int, float]]] = {m: [] for m in machines}
        
        # 计算每台机器上作业的调度顺序
        for machine in machines:
            machine_jobs = []
            
            for job, group in assignment.items():
                if group.machine == machine:
                    rect = self._find_anchor_rectangle(job, group, anchor_groups)
                    theta = self.compute_theta(job, assignment, anchor_groups)
                    machine_jobs.append((job, rect.processing_time, theta))
            
            # 按θ升序排序
            machine_jobs.sort(key=lambda x: x[2])
            schedule[machine] = [(j, p) for j, p, _ in machine_jobs]
            
        return schedule
    
    def calculate_metrics(self, schedule: Dict[int, List[Tuple[int, float]]],
                          weights: Dict[int, float],
                          machines: List[int]) -> Tuple[float, float]:
        """
        计算加权完成时间和负载方差
        
        Args:
            schedule: 调度表
            weights: 作业权重
            machines: 机器列表
            
        Returns:
            (加权完成时间, 负载方差)
        """
        weighted_completion_time = 0.0
        loads = []
        
        for machine in machines:
            start_time = 0
            for job, proc_time in schedule[machine]:
                completion_time = start_time + proc_time
                weighted_completion_time += weights[job] * completion_time
                start_time += proc_time
            loads.append(start_time)
        
        # 计算负载方差
        avg_load = sum(loads) / len(machines)
        load_variance = sum((l - avg_load) ** 2 for l in loads) / len(machines)
        
        return weighted_completion_time, load_variance


def solve(x_matrix, jobs: List[int], machines: List[int],
          processing_times: Dict[int, Dict[int, float]],
          weights: Dict[int, float],
          alpha: float = 0.3, beta: float = 12.1) -> Tuple[float, float]:
    """
    便捷函数：求解加权完成时间问题的舍入解
    
    Args:
        x_matrix: LP松弛解的三维数组
        jobs: 作业列表
        machines: 机器列表
        processing_times: 处理时间字典 p[j][i]
        weights: 作业权重字典 w[j]
        alpha: 时间膨胀参数
        beta: 网格密度参数
        
    Returns:
        (加权完成时间, 负载方差)
    """
    scheduler = RoundingScheduler(alpha=alpha, beta=beta)
    return scheduler.round(x_matrix, jobs, machines, processing_times, weights)


if __name__ == '__main__':
    import numpy as np
    
    # 简单测试
    print("Rounding Algorithm Module")
    print("这是一个加权完成时间问题的舍入算法实现")
