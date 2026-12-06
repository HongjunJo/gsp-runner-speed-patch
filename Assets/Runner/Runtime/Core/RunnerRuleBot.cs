namespace GSP.Runner
{
    public static class RunnerRuleBot
    {
        public static int SelectAction(RunnerSimulation simulation)
        {
            if (!simulation.IsDecisionTick || !simulation.Grounded || simulation.Terminated) return 0;
            RunnerSettings settings = simulation.Settings;
            foreach (RunnerObstacle obstacle in simulation.Obstacles)
            {
                if (obstacle.X + obstacle.Width + settings.PlayerWidth * 0.5 < simulation.Distance) continue;
                RunnerCourse.JumpWindow(settings, obstacle, out double earliest, out double latest);
                // 첫 안전 결정에서 점프해 다음 장애물을 위한 착지 시간을 확보하는 고정 규칙이다.
                return simulation.CourseTime > earliest + 1e-8 && simulation.CourseTime < latest - 1e-8 ? 1 : 0;
            }
            return 0;
        }
    }
}
