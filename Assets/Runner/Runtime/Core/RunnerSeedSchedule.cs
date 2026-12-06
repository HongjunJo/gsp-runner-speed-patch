using System;
using System.Collections.Generic;

namespace GSP.Runner
{
    /// <summary>게임 RNG와 별도로 Episode의 코스 Seed를 고정 순서로 선택합니다.</summary>
    public static class RunnerSeedSchedule
    {
        public const string Version = "runner-training-seeds-v1";
        public const int TrainingStart = 10000;
        public const int TrainingCount = 1000;
        public const int ValidationStart = 20000;
        public const int ValidationCount = 100;
        public const int HeldOutStart = 30000;
        public const int HeldOutCount = 100;

        public static int GetSeed(int start, int count, long episodeIndex)
        {
            ValidateRange(start, count);
            if (episodeIndex < 0) throw new ArgumentOutOfRangeException(nameof(episodeIndex));
            return checked(start + (int)(episodeIndex % count));
        }

        public static void ValidateTrainingRange(int start, int count)
        {
            ValidateRange(start, count);
            long end = (long)start + count - 1;
            if (Overlaps(start, end, ValidationStart, ValidationCount) ||
                Overlaps(start, end, HeldOutStart, HeldOutCount))
                throw new ArgumentException("Training seeds overlap reserved validation or held-out seeds.");
        }

        public static void ValidateRange(int start, int count)
        {
            if (count <= 0 || count > 100000) throw new ArgumentOutOfRangeException(nameof(count));
            if ((long)start + count - 1 > int.MaxValue)
                throw new ArgumentOutOfRangeException(nameof(start), "Seed range exceeds Int32.");
        }

        private static bool Overlaps(long start, long end, long reservedStart, int reservedCount) =>
            start <= reservedStart + reservedCount - 1 && end >= reservedStart;
    }

    public static class RunnerTrainingCurriculum
    {
        public const string Version = "runner-curriculum-v2";
        public const string WithoutPracticeVersion = "runner-curriculum-v1";
        public const string CompletionGatedVersion = "runner-curriculum-completion-gated-v1";
        public const int FinalObstaclePracticeInterval = 5;
        public const string StandardVariant = "standard";
        public const string FinalObstaclePracticeVariant = "final-obstacle-practice";

        public sealed class Phase
        {
            public string Id { get; }
            public long StartDecision { get; }
            public int ObstacleLimit { get; }

            internal Phase(string id, long startDecision, int obstacleLimit)
            {
                Id = id;
                StartDecision = startDecision;
                ObstacleLimit = obstacleLimit;
            }
        }

        private static readonly Phase ThreeObstacles = new Phase("three-obstacles", 0, 3);
        private static readonly Phase SixObstacles = new Phase("six-obstacles", 25000, 6);
        private static readonly Phase FullCourse = new Phase("full-course", 50000, 0);

        public sealed class CompletionGate
        {
            public const int WindowSize = 100;
            public const int RequiredCompletions = 70;
            private static readonly Phase[] Phases =
            {
                ThreeObstacles, new Phase("six-obstacles", 0, 6), new Phase("nine-obstacles", 0, 9),
                new Phase("twelve-obstacles", 0, 12), new Phase("fifteen-obstacles", 0, 15),
                new Phase("full-course", 0, 0)
            };
            private readonly Queue<bool> results = new Queue<bool>(WindowSize);
            private int phaseIndex;
            private int completions;

            public Phase Current => Phases[phaseIndex];

            public bool RecordResult(bool completed)
            {
                if (phaseIndex == Phases.Length - 1) return false;
                if (results.Count == WindowSize && results.Dequeue()) completions--;
                results.Enqueue(completed);
                if (completed) completions++;
                if (results.Count < WindowSize || completions < RequiredCompletions) return false;

                phaseIndex++;
                completions = 0;
                results.Clear();
                return true;
            }
        }

        public static Phase AtEpisodeStart(long trainingDecisions, bool startsAtFullCourse = false)
        {
            if (trainingDecisions < 0) throw new ArgumentOutOfRangeException(nameof(trainingDecisions));
            if (startsAtFullCourse || trainingDecisions >= FullCourse.StartDecision) return FullCourse;
            if (trainingDecisions >= SixObstacles.StartDecision) return SixObstacles;
            return ThreeObstacles;
        }

        public static bool IsFinalObstaclePractice(long fullCourseEpisodeNumber) =>
            fullCourseEpisodeNumber > 0 && fullCourseEpisodeNumber % FinalObstaclePracticeInterval == 0;
    }
}
