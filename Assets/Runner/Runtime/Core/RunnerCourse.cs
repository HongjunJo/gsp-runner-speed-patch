using System;
using System.Collections.Generic;

namespace GSP.Runner
{
    public sealed class RunnerObstacle
    {
        public int Index { get; }
        public double X { get; }
        public double Width { get; }
        public double Height { get; }
        public double BaseGap { get; }

        internal RunnerObstacle(int index, double x, double width, double height, double baseGap)
        {
            Index = index;
            X = x;
            Width = width;
            Height = height;
            BaseGap = baseGap;
        }
    }

    public static class RunnerCourse
    {
        public static IReadOnlyList<RunnerObstacle> Generate(RunnerSettings settings, int seed)
        {
            settings.Validate();
            var random = new CourseRandom(seed);
            var obstacles = new List<RunnerObstacle>();
            double x = 0;
            while (true)
            {
                // 속도와 간격 패치가 난수 소비를 바꾸지 않아 같은 Seed의 장애물 식별이 유지된다.
                double gap = 0.9 + 0.2 * random.Next();
                double width = 0.6 + 0.3 * random.Next();
                double height = 0.5 + 0.3 * random.Next();
                x += settings.ObstacleSpacing * gap;
                if (x + width + settings.PlayerWidth * 0.5 >= settings.FinishDistance) break;
                obstacles.Add(new RunnerObstacle(obstacles.Count, x, width, height, gap));
            }
            ValidateFeasibility(settings, obstacles);
            return obstacles.AsReadOnly();
        }

        internal static IReadOnlyList<RunnerObstacle> UseTrainingPrefix(RunnerSettings settings,
            IReadOnlyList<RunnerObstacle> course, int obstacleLimit)
        {
            if (obstacleLimit == 0) return course;
            if (obstacleLimit > course.Count)
                throw new ArgumentException("The baseline course does not contain enough obstacles for this training phase.");

            RunnerObstacle last = course[obstacleLimit - 1];
            double clearance = last.X + last.Width + settings.PlayerWidth * 0.5;
            double nextContact = obstacleLimit < course.Count
                ? course[obstacleLimit].X - settings.PlayerWidth * 0.5 : settings.FinishDistance;
            // 마지막 장애물 뒤의 여유 구간에서 종료해 기준 코스의 접두부를 그대로 유지합니다.
            settings.FinishDistance = clearance + (nextContact - clearance) * 0.5;
            if (settings.FinishDistance <= clearance)
                throw new ArgumentException("The training prefix has no safe finish beyond its last obstacle.");

            var prefix = new RunnerObstacle[obstacleLimit];
            for (int i = 0; i < prefix.Length; i++) prefix[i] = course[i];
            return Array.AsReadOnly(prefix);
        }

        internal static int FinalObstaclePracticeStartTick(RunnerSettings settings, IReadOnlyList<RunnerObstacle> course)
        {
            if (course.Count < 2)
                throw new ArgumentException("Final obstacle practice requires at least two baseline obstacles.");

            RunnerObstacle previous = course[course.Count - 2];
            RunnerObstacle last = course[course.Count - 1];
            double previousExit = (previous.X + previous.Width + settings.PlayerWidth * 0.5) / settings.Speed;
            double decisionPeriod = RunnerSettings.TickSeconds * RunnerSettings.DecisionTicks;
            // 기준 코스의 결정 격자를 유지하면서 앞 장애물과 겹치지 않는 첫 위치에서 시작합니다.
            int startTick = (int)Math.Ceiling((previousExit + 1e-8) / decisionPeriod) * RunnerSettings.DecisionTicks;
            JumpWindow(settings, last, out double earliest, out double latest);
            int earliestJumpTick = (int)Math.Ceiling((earliest + 1e-8) / decisionPeriod) * RunnerSettings.DecisionTicks;
            if (Math.Max(startTick, earliestJumpTick) * RunnerSettings.TickSeconds >= latest - 1e-8)
                throw new ArgumentException("Final obstacle practice has no safe jump on the baseline decision grid.");
            return startTick;
        }

        public static void JumpWindow(RunnerSettings settings, RunnerObstacle obstacle,
            out double earliest, out double latest)
        {
            double discriminant = settings.JumpVelocity * settings.JumpVelocity - 2 * settings.Gravity * obstacle.Height;
            if (discriminant <= 0) throw new ArgumentException("Obstacle exceeds jump apex.");
            double root = Math.Sqrt(discriminant);
            double ascent = (settings.JumpVelocity - root) / settings.Gravity;
            double descent = (settings.JumpVelocity + root) / settings.Gravity;
            earliest = (obstacle.X + obstacle.Width + settings.PlayerWidth * 0.5) / settings.Speed - descent;
            latest = (obstacle.X - settings.PlayerWidth * 0.5) / settings.Speed - ascent;
        }

        public static IReadOnlyList<int> ValidateFeasibility(RunnerSettings settings,
            IReadOnlyList<RunnerObstacle> obstacles)
        {
            var witness = new List<int>();
            int nextGroundedDecision = 0;
            int flightTicks = (int)Math.Ceiling(2 * settings.JumpVelocity / settings.Gravity / RunnerSettings.TickSeconds - 1e-10);
            foreach (RunnerObstacle obstacle in obstacles)
            {
                JumpWindow(settings, obstacle, out double earliest, out double latest);
                // 증명용 입력도 사람/정책과 같은 결정 격자에서만 점프한다. 불가능한 패치를 몰래 완화하지 않는다.
                int decision = Math.Max(nextGroundedDecision,
                    (int)Math.Ceiling((earliest + 1e-8) / (RunnerSettings.TickSeconds * RunnerSettings.DecisionTicks)) * RunnerSettings.DecisionTicks);
                if (decision * RunnerSettings.TickSeconds >= latest - 1e-8)
                    throw new ArgumentException($"Unplayable course: obstacle {obstacle.Index} has no safe grounded decision window. Speed={settings.Speed}, spacing={settings.ObstacleSpacing}.");
                witness.Add(decision);
                nextGroundedDecision = ((decision + flightTicks + RunnerSettings.DecisionTicks - 1) / RunnerSettings.DecisionTicks) * RunnerSettings.DecisionTicks;
            }
            return witness.AsReadOnly();
        }

        private struct CourseRandom
        {
            private uint state;
            public CourseRandom(int seed) { state = unchecked((uint)seed) ^ 0xA341316Cu; if (state == 0) state = 1; }
            public double Next()
            {
                state ^= state << 13;
                state ^= state >> 17;
                state ^= state << 5;
                return state / 4294967296.0;
            }
        }
    }
}
