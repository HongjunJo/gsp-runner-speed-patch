using System;

namespace GSP.Runner
{
    [Serializable]
    public sealed class RunnerSettings
    {
        public const string ContractVersion = "runner-v1";
        public const double TickSeconds = 0.02;
        public const int DecisionTicks = 5;
        public const int ObservationSize = 10;
        public double Speed = 6.0;
        public double ObstacleSpacing = 8.0;
        public double FinishDistance = 150.0;
        public double JumpVelocity = 9.0;
        public double Gravity = 25.0;
        public double PlayerWidth = 0.6;
        public double PlayerHeight = 1.0;

        public RunnerSettings Copy() => (RunnerSettings)MemberwiseClone();

        public void Validate()
        {
            Positive(Speed, nameof(Speed));
            Positive(ObstacleSpacing, nameof(ObstacleSpacing));
            Positive(FinishDistance, nameof(FinishDistance));
            Positive(JumpVelocity, nameof(JumpVelocity));
            Positive(Gravity, nameof(Gravity));
            Positive(PlayerWidth, nameof(PlayerWidth));
            Positive(PlayerHeight, nameof(PlayerHeight));
            if (FinishDistance > 100000 || ObstacleSpacing < 0.1)
                throw new ArgumentException("Course allocation safety limit exceeded.");
            double apex = JumpVelocity * JumpVelocity / (2 * Gravity);
            double flightTicks = 2 * JumpVelocity / Gravity / TickSeconds;
            double episodeTicks = FinishDistance / Speed / TickSeconds;
            if (double.IsInfinity(apex) || double.IsNaN(apex) ||
                double.IsInfinity(flightTicks) || double.IsNaN(flightTicks) ||
                flightTicks > int.MaxValue / 2.0 || episodeTicks > int.MaxValue / 2.0)
                throw new ArgumentException("Derived trajectory or episode tick range is not representable.");
            if (apex <= 0.8)
                throw new ArgumentException("Jump apex must clear the maximum obstacle height (0.8).");
        }

        private static void Positive(double value, string name)
        {
            if (double.IsNaN(value) || double.IsInfinity(value) || value <= 0)
                throw new ArgumentOutOfRangeException(name, "A finite positive value is required.");
        }
    }
}
