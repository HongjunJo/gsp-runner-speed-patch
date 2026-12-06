using System;
using System.Collections.Generic;

namespace GSP.Runner
{
    public sealed class RunnerStep
    {
        public int Tick;
        public double Time;
        public int SelectedAction;
        public int AppliedAction;
        public bool ActionAccepted;
        public string ActionReason;
        public bool Jumped;
        public bool Landed;
        public bool Collided;
        public int ObstacleIndex = -1;
        public int ObstaclesCleared;
        public double Distance;
        public double Height;
        public double Reward;
        public double ClearanceReward;
        public double TotalReward;
        public string EndReason;
    }

    public sealed class RunnerSimulation
    {
        public const string BaselineRewardVersion = "runner-reward-v1";
        public const string TrainingRewardVersion = "runner-reward-obstacle-clear-v1";
        public const double ObstacleClearanceReward = 0.05;

        private readonly RunnerSettings settings;
        private double jumpStart = double.NegativeInfinity;
        private double terminalTime;
        public RunnerSettings Settings => settings.Copy();
        public int Seed { get; }
        public IReadOnlyList<RunnerObstacle> Obstacles { get; }
        public int Tick { get; private set; }
        public double CourseTime => Terminated ? terminalTime : (StartTick + Tick) * RunnerSettings.TickSeconds;
        public double Time => CourseTime - StartTime;
        public int StartTick { get; }
        public double StartTime => StartTick * RunnerSettings.TickSeconds;
        public double StartDistance { get; }
        public double Distance { get; private set; }
        public double DistanceTraveled => Distance - StartDistance;
        public double Height { get; private set; }
        public double VerticalVelocity => Grounded ? 0 : settings.JumpVelocity - settings.Gravity * (CourseTime - jumpStart);
        public bool Grounded => Height <= 1e-10;
        public bool Terminated { get; private set; }
        public string EndReason { get; private set; } = "Running";
        public double TotalReward { get; private set; }
        public int ClearedObstacles { get; private set; }
        public double ClearanceRewardPerObstacle { get; }
        public double ProgressRewardDistance { get; }
        public RunnerTrainingCurriculum.Phase TrainingPhase { get; }
        public bool FinalObstaclePractice { get; }
        public string RewardVersion => ClearanceRewardPerObstacle > 0 ? TrainingRewardVersion : BaselineRewardVersion;
        public bool IsDecisionTick => Tick % RunnerSettings.DecisionTicks == 0;
        public event Action<RunnerStep> Stepped;

        public RunnerSimulation(RunnerSettings settings, int seed, bool awardObstacleClearance = false,
            RunnerTrainingCurriculum.Phase trainingPhase = null, bool finalObstaclePractice = false)
        {
            if (finalObstaclePractice && (!awardObstacleClearance || trainingPhase?.ObstacleLimit != 0))
                throw new ArgumentException("Final obstacle practice is available only in full-course training.");
            this.settings = settings.Copy();
            Seed = seed;
            ProgressRewardDistance = this.settings.FinishDistance;
            TrainingPhase = trainingPhase;
            FinalObstaclePractice = finalObstaclePractice;
            IReadOnlyList<RunnerObstacle> course = RunnerCourse.Generate(this.settings, seed);
            if (finalObstaclePractice)
            {
                StartTick = RunnerCourse.FinalObstaclePracticeStartTick(this.settings, course);
                StartDistance = StartTime * this.settings.Speed;
                Distance = StartDistance;
                Obstacles = Array.AsReadOnly(new[] { course[course.Count - 1] });
            }
            else Obstacles = RunnerCourse.UseTrainingPrefix(this.settings, course, trainingPhase?.ObstacleLimit ?? 0);
            ClearanceRewardPerObstacle = awardObstacleClearance ? ObstacleClearanceReward : 0;
        }

        public RunnerStep Step(int selectedAction)
        {
            if (Terminated) throw new InvalidOperationException("Restart with a new RunnerSimulation after termination.");
            if (selectedAction < 0 || selectedAction > 1) throw new ArgumentOutOfRangeException(nameof(selectedAction));
            var result = new RunnerStep { Tick = Tick, SelectedAction = selectedAction, EndReason = "Running" };
            bool wasGrounded = Grounded;
            result.ActionAccepted = IsDecisionTick && (selectedAction == 0 || wasGrounded);
            result.ActionReason = !IsDecisionTick ? "NotDecisionTick" : selectedAction == 1 && !wasGrounded ? "Airborne" : "Accepted";
            if (result.ActionAccepted && selectedAction == 1)
            {
                jumpStart = CourseTime;
                result.AppliedAction = 1;
                result.Jumped = true;
            }
            double startTime = CourseTime;
            double finishTime = settings.FinishDistance / settings.Speed;
            double endTime = Math.Min(startTime + RunnerSettings.TickSeconds, finishTime);
            double oldDistance = Distance;
            // 제한 시간에 닿는 틱은 곱셈 반올림 때문에 결승선을 놓치지 않게 합니다.
            double proposedDistance = endTime >= finishTime
                ? settings.FinishDistance : Math.Min(settings.FinishDistance, endTime * settings.Speed);
            double collisionTime = double.PositiveInfinity;
            for (int i = ClearedObstacles; i < Obstacles.Count; i++)
            {
                RunnerObstacle obstacle = Obstacles[i];
                double enter = (obstacle.X - settings.PlayerWidth * 0.5) / settings.Speed;
                double exit = (obstacle.X + obstacle.Width + settings.PlayerWidth * 0.5) / settings.Speed;
                if (enter > endTime || obstacle.X - settings.PlayerWidth * 0.5 > proposedDistance) break;
                double from = Math.Max(startTime, enter);
                double to = Math.Min(endTime, exit);
                if (from > to || exit < startTime) continue;
                double at = FirstLowTime(from, to, obstacle.Height);
                if (at < collisionTime)
                {
                    collisionTime = at;
                    result.ObstacleIndex = obstacle.Index;
                }
            }
            if (!double.IsPositiveInfinity(collisionTime))
            {
                result.Collided = true;
                Terminated = true;
                EndReason = "Collision";
                terminalTime = collisionTime;
                Distance = collisionTime * settings.Speed;
                Height = JumpHeight(collisionTime);
            }
            else
            {
                Distance = proposedDistance;
                Height = JumpHeight(endTime);
                if (Distance >= settings.FinishDistance)
                {
                    Terminated = true;
                    EndReason = "Completed";
                    terminalTime = endTime;
                }
            }
            result.Landed = !result.Collided && (!wasGrounded || result.Jumped) && Grounded;
            int previousCleared = ClearedObstacles;
            // 충돌 판정 구간을 완전히 벗어났을 때만 장애물을 통과한 것으로 기록합니다.
            while (ClearedObstacles < Obstacles.Count &&
                Obstacles[ClearedObstacles].Index != result.ObstacleIndex &&
                Obstacles[ClearedObstacles].X + Obstacles[ClearedObstacles].Width + settings.PlayerWidth * 0.5 < Distance)
                ClearedObstacles++;
            result.ObstaclesCleared = ClearedObstacles - previousCleared;
            result.ClearanceReward = result.ObstaclesCleared * ClearanceRewardPerObstacle;
            result.Reward = (Distance - oldDistance) / ProgressRewardDistance +
                (EndReason == "Completed" ? 1 : EndReason == "Collision" ? -1 : 0) + result.ClearanceReward;
            TotalReward += result.Reward;
            Tick++;
            result.Time = (result.Collided ? collisionTime : endTime) - StartTime;
            result.Distance = Distance;
            result.Height = Height;
            result.TotalReward = TotalReward;
            result.EndReason = EndReason;
            Stepped?.Invoke(result);
            return result;
        }

        private double JumpHeight(double time)
        {
            double age = time - jumpStart;
            if (double.IsInfinity(age) || age < 0) return 0;
            return Math.Max(0, settings.JumpVelocity * age - settings.Gravity * age * age * 0.5);
        }

        private double FirstLowTime(double from, double to, double height)
        {
            // 포물선의 구간 최솟값은 양 끝에 있으므로 하강 접촉 시각까지 계산해 고속 관통을 막는다.
            if (JumpHeight(from) <= height + 1e-10) return from;
            if (JumpHeight(to) > height + 1e-10) return double.PositiveInfinity;
            double root = Math.Sqrt(settings.JumpVelocity * settings.JumpVelocity - 2 * settings.Gravity * height);
            return Math.Max(from, jumpStart + (settings.JumpVelocity + root) / settings.Gravity);
        }

        public float[] Observe()
        {
            var observation = new float[RunnerSettings.ObservationSize];
            observation[0] = Grounded ? 1 : 0;
            observation[1] = (float)(Height / 3);
            observation[2] = (float)(VerticalVelocity / 15);
            observation[3] = (float)(settings.Speed / 20);
            int index = ClearedObstacles;
            for (int n = 0; n < 2; n++)
            {
                int offset = 4 + 3 * n;
                if (index + n >= Obstacles.Count) { observation[offset] = 1; continue; }
                RunnerObstacle obstacle = Obstacles[index + n];
                observation[offset] = (float)Math.Max(-1, Math.Min(1, (obstacle.X - Distance) / 30));
                observation[offset + 1] = (float)(obstacle.Width / 2);
                observation[offset + 2] = (float)(obstacle.Height / 3);
            }
            return observation;
        }
    }
}
