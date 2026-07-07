import { useState, useEffect } from 'react';
import { CheckCircle2, Circle, Loader2 } from 'lucide-react';
import { api } from '../api';

export interface TimelineStep {
  id: string;
  name: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  time?: string;
}

export function Timeline() {
  const [steps, setSteps] = useState<TimelineStep[]>([]);
  const [loading, setLoading] = useState(true);

  // Poll timeline every 2 seconds
  useEffect(() => {
    const fetchTimeline = async () => {
      try {
        // Fetch experiments to get the latest active one (assume id=1 for now if seeded)
        // In a real app we'd pass the specific experimentId
        const exps = await api.getExperiments();
        if (exps && exps.length > 0) {
          const latestExpId = exps[exps.length - 1].id;
          const logs = await api.getTimeline(latestExpId);
          
          // Map backend TaskLog -> UI steps
          const newSteps = logs.map((log: any) => ({
            id: log.id.toString(),
            name: log.name.replace('task_', '').replace(/_/g, ' ').toUpperCase(),
            status: log.status.toLowerCase() === 'running' ? 'running' : 
                    log.status.toLowerCase() === 'completed' ? 'completed' : 
                    log.status.toLowerCase() === 'failed' ? 'failed' : 'pending',
            time: log.completed_at ? new Date(log.completed_at + 'Z').toLocaleTimeString() : undefined
          }));
          
          if (newSteps.length > 0) {
            setSteps(newSteps);
          } else {
            // Placeholder if no logs yet
            setSteps([{ id: '0', name: 'Initializing Celery Chain...', status: 'running' }]);
          }
        }
      } catch(e) {
        console.error(e);
      } finally {
        setLoading(false);
      }
    };

    fetchTimeline();
    const interval = setInterval(fetchTimeline, 2000);
    return () => clearInterval(interval);
  }, []);

  if (loading && steps.length === 0) return <div className="p-8 text-white/50 animate-pulse">Connecting to Worker Node...</div>;

  return (
    <div>
      <h2 className="text-2xl font-bold mb-6">Live Execution Timeline</h2>
      <div className="bg-white/5 border border-white/10 p-6 rounded-2xl backdrop-blur-sm min-h-[400px]">
        <div className="relative border-l border-white/10 ml-3 md:ml-6 space-y-8 py-4">
          {steps.length === 0 ? (
             <div className="pl-8 text-white/40">No tasks running. Start a new experiment!</div>
          ) : (
            steps.map((step) => (
              <div key={step.id} className="relative pl-8">
                {/* Status Icon */}
                <div className="absolute -left-3 top-0.5 bg-black rounded-full">
                  {step.status === 'completed' && <CheckCircle2 className="w-6 h-6 text-emerald-400" />}
                  {step.status === 'running' && <Loader2 className="w-6 h-6 text-blue-400 animate-spin" />}
                  {step.status === 'pending' && <Circle className="w-6 h-6 text-white/20" />}
                  {step.status === 'failed' && <Circle className="w-6 h-6 text-red-500 fill-red-500/20" />}
                </div>
                
                <div className="flex flex-col">
                  <span className={`text-lg font-medium tracking-tight ${
                    step.status === 'completed' ? 'text-white' : 
                    step.status === 'running' ? 'text-blue-400' : 'text-white/40'
                  }`}>
                    {step.name}
                  </span>
                  {step.time && (
                    <span className="text-sm text-white/40 mt-1 font-mono">
                      {step.time}
                    </span>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
