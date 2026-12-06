using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.Json;
using GSP.Runner;

int start = int.Parse(args[0]);
int count = int.Parse(args[1]);
if (args.Length == 3 && args[2] == "--rule-speed")
{
    foreach (int speed in new[] { 6, 7, 8 })
    foreach (int seed in Enumerable.Range(start, count))
    {
        var run = new RunnerSimulation(new RunnerSettings { Speed = speed }, seed);
        var jumps = new List<int>();
        while (!run.Terminated)
        {
            var step = run.Step(RunnerRuleBot.SelectAction(run));
            if (step.Jumped) jumps.Add(step.Tick);
        }
        Console.WriteLine(JsonSerializer.Serialize(new {
            seed, speed, run.EndReason, jumps,
            course = run.Obstacles.Select(o => new { x = o.X, width = o.Width, height = o.Height })
        }));
    }
    return;
}
bool paper = args.Length >= 3 && args[2] == "--paper";
int rolloutSpeed = paper && args.Length == 4 ? int.Parse(args[3]) : 6;
var runs = Enumerable.Range(start, count).Select(seed => new RunnerSimulation(new RunnerSettings { Speed = rolloutSpeed }, seed)).ToArray();
var earlyJumps = runs.Select(_ => new List<int>()).ToArray();
var lastJumps = runs.Select(_ => new List<int>()).ToArray();
var decisions = paper ? runs.Select(_ => new List<PaperDecision>()).ToArray() : null;
var collisionObstacles = paper ? new int?[count] : null;
while (runs.Any(run => !run.Terminated))
{
    Console.WriteLine(JsonSerializer.Serialize(runs.Select(run => run.Terminated ? null : new
    {
        observation = run.Observe(),
        finalObstacle = AtFinalObstacle(run),
        safeJump = AtFinalObstacle(run) && RunnerRuleBot.SelectAction(run) == 1
    })));
    int[] actions = JsonSerializer.Deserialize<int[]>(Console.ReadLine() ?? throw new InvalidOperationException("Missing actions."));
    if (actions.Length != count) throw new ArgumentException("Wrong action count.");
    for (int i = 0; i < runs.Length; i++)
    {
        RunnerSimulation run = runs[i];
        for (int tick = 0; tick < RunnerSettings.DecisionTicks && !run.Terminated; tick++)
        {
            bool final = AtFinalObstacle(run);
            bool grounded = paper && tick == 0 && run.Grounded;
            var step = run.Step(tick == 0 ? actions[i] : 0);
            if (step.Jumped) (final ? lastJumps[i] : earlyJumps[i]).Add(step.Tick);
            if (paper && tick == 0)
                decisions[i].Add(new PaperDecision(step.Tick, final, grounded, step.SelectedAction, step.Jumped));
            if (paper && step.Collided) collisionObstacles[i] = step.ObstacleIndex + 1;
        }
    }
}
if (paper)
{
    Console.WriteLine(JsonSerializer.Serialize(runs.Select((run, i) =>
    {
        bool reachedFinal = run.ClearedObstacles >= run.Obstacles.Count - 1;
        RunnerCourse.JumpWindow(run.Settings, run.Obstacles[^1], out double earliest, out double latest);
        double? jumpTime = lastJumps[i].Count == 0 ? null : lastJumps[i][0] * RunnerSettings.TickSeconds;
        string timing = !reachedFinal ? "not_reached" : !jumpTime.HasValue ? "no_jump" :
            jumpTime <= earliest + 1e-8 ? "early" : jumpTime >= latest - 1e-8 ? "late" : "safe";
        return new
        {
            seed = run.Seed, distance = run.Distance, cleared = run.ClearedObstacles,
            reachedFinalObstacle = reachedFinal, reason = run.EndReason, totalObstacles = run.Obstacles.Count,
            collisionObstacle = collisionObstacles[i], earliest, latest, jumpTime, timing,
            earlyJumps = earlyJumps[i], lastJumps = lastJumps[i], decisions = decisions[i],
            gameTime = run.Time, course = run.Obstacles, settings = run.Settings,
            tickSeconds = RunnerSettings.TickSeconds, decisionTicks = RunnerSettings.DecisionTicks
        };
    }), new JsonSerializerOptions { IncludeFields = true }));
    return;
}
Console.WriteLine(JsonSerializer.Serialize(runs.Select((run, i) => new
{
    seed = run.Seed, distance = run.Distance, cleared = run.ClearedObstacles,
    reachedFinalObstacle = run.ClearedObstacles >= run.Obstacles.Count - 1,
    reason = run.EndReason, earlyJumps = earlyJumps[i], lastJumps = lastJumps[i]
})));

static bool AtFinalObstacle(RunnerSimulation run) => run.ClearedObstacles == run.Obstacles.Count - 1;

record PaperDecision(int tick, bool finalObstacle, bool grounded, int selectedAction, bool jumped);
