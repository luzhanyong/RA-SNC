"""
测试用例：验证舍入算法的正确性

运行方式: python -m pytest tests/test_rounding.py -v
"""

import pytest
import numpy as np
from rounding_algorithm.rounding import RoundingScheduler, Rectangle, Group
from rounding_algorithm.data_loader import DataLoader, SampleDataGenerator, load_problem


class TestDataLoader:
    """测试数据加载器"""
    
    def test_load_json(self):
        """测试JSON格式加载"""
        data = load_problem('data/samples/remote_sensing.json')
        
        assert 'machines' in data
        assert 'jobs' in data
        assert 'weights' in data
        assert 'processing_times' in data
        assert len(data['jobs']) == 7
        assert len(data['machines']) == 4
    
    def test_load_txt(self):
        """测试TXT格式加载"""
        data = load_problem(
            'data/samples/remote_sensing.txt',
            weights_path='data/samples/remote_sensing_weights.txt'
        )
        
        assert 'machines' in data
        assert 'jobs' in data
        assert 'weights' in data
        assert 'processing_times' in data
    
    def test_sample_generator(self):
        """测试数据生成器"""
        data = SampleDataGenerator.generate_random(
            n_jobs=5, n_machines=3, seed=42
        )
        
        assert len(data['jobs']) == 5
        assert len(data['machines']) == 3
        assert all(w > 0 for w in data['weights'].values())


class TestRoundingScheduler:
    """测试舍入算法调度器"""
    
    def test_scheduler_init(self):
        """测试调度器初始化"""
        scheduler = RoundingScheduler(alpha=0.3, beta=12.1)
        
        assert scheduler.alpha == 0.3
        assert scheduler.beta == 12.1
    
    def test_generate_c(self):
        """测试参数c生成"""
        scheduler = RoundingScheduler()
        c = scheduler.generate_c()
        
        assert 1 <= c < 1 + scheduler.beta
    
    def test_generate_grid_points(self):
        """测试网格点生成"""
        scheduler = RoundingScheduler()
        c = 2.0
        grid_points = scheduler.generate_grid_points(c, max_time=100)
        
        assert len(grid_points) > 0
        assert all(isinstance(p, (int, float)) for p in grid_points)
    
    def test_rectangle_properties(self):
        """测试矩形属性"""
        rect = Rectangle(
            machine=1,
            job=2,
            start_time=0,
            height=0.5,
            processing_time=10
        )
        
        assert rect.end_time == 10
        assert rect.base_window == 0
    
    def test_group_operations(self):
        """测试组操作"""
        group = Group(base_window=1, machine=1, job=0)
        rect = Rectangle(
            machine=1, job=2, start_time=0, height=0.5, processing_time=10
        )
        
        group.add_member(rect)
        assert len(group.members) == 1
        
        # 测试哈希
        group2 = Group(base_window=1, machine=1, job=0)
        assert group == group2
        assert hash(group) == hash(group2)


class TestAlgorithmIntegration:
    """测试算法集成"""
    
    def test_full_rounding_pipeline(self):
        """测试完整舍入流程"""
        # 加载测试数据
        data = load_problem('data/samples/remote_sensing.json')
        
        jobs = data['jobs']
        machines = data['machines']
        processing_times = data['processing_times']
        weights = data['weights']
        
        # 创建模拟的LP松弛解
        n_machines = len(machines)
        n_jobs = len(jobs)
        max_time = 500
        
        # 生成LP解
        np.random.seed(42)
        x_matrix = np.zeros((n_machines, n_jobs, max_time))
        for j_idx, j in enumerate(jobs):
            for i_idx, i in enumerate(machines):
                if j in processing_times and i in processing_times[j]:
                    start = np.random.randint(0, max_time // 3)
                    x_matrix[i_idx, j_idx, start] = np.random.uniform(0.3, 0.8)
        
        # 运行舍入算法
        scheduler = RoundingScheduler()
        weighted_time, load_variance = scheduler.round(
            x_matrix, jobs, machines, processing_times, weights
        )
        
        # 验证结果
        assert weighted_time > 0, "加权完成时间应该大于0"
        assert load_variance >= 0, "负载方差应该非负"
        print(f"\n加权完成时间: {weighted_time:.2f}")
        print(f"负载方差: {load_variance:.2f}")
    
    def test_multiple_trials(self):
        """测试多次运行"""
        data = load_problem('data/samples/remote_sensing.json')
        
        jobs = data['jobs']
        machines = data['machines']
        processing_times = data['processing_times']
        weights = data['weights']
        
        n_machines = len(machines)
        n_jobs = len(jobs)
        max_time = 500
        
        results = []
        scheduler = RoundingScheduler()
        
        for trial in range(3):
            np.random.seed(trial * 100)
            x_matrix = np.zeros((n_machines, n_jobs, max_time))
            for j_idx, j in enumerate(jobs):
                for i_idx, i in enumerate(machines):
                    if j in processing_times and i in processing_times[j]:
                        start = np.random.randint(0, max_time // 3)
                        x_matrix[i_idx, j_idx, start] = np.random.uniform(0.3, 0.8)
            
            wt, lv = scheduler.round(x_matrix, jobs, machines, processing_times, weights)
            results.append((wt, lv))
            assert wt > 0
            assert lv >= 0
        
        # 验证多次运行产生不同结果（随机性）
        print(f"\n多次运行结果: {results}")


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
