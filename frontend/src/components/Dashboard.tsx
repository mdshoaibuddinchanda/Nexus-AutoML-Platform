import { useEffect, useState } from 'react';
import { Activity, Database, GitMerge, LayoutDashboard, BrainCircuit } from 'lucide-react';
import { api } from '../api';

interface MetricCardProps {
  title: string;
  value: string | number;
  icon: React.ReactNode;
  trend?: string;
  trendUp?: boolean;
}

function MetricCard({ title, value, icon, trend, trendUp }: MetricCardProps) {
  return (
    <div className="bg-white/5 border border-white/10 p-6 rounded-2xl backdrop-blur-sm transition-all hover:bg-white/10 hover:-translate-y-1 hover:shadow-[0_0_30px_-5px_rgba(59,130,246,0.3)] duration-300">
      <div className="flex justify-between items-start mb-4">
        <h3 className="text-white/60 font-medium">{title}</h3>
        <div className="p-2 bg-blue-500/20 rounded-lg text-blue-400">
          {icon}
        </div>
      </div>
      <div className="flex items-end gap-3">
        <span className="text-3xl font-bold text-white tracking-tight">{value}</span>
        {trend && (
          <span className={`text-sm mb-1 ${trendUp ? 'text-emerald-400' : 'text-red-400'}`}>
            {trend}
          </span>
        )}
      </div>
    </div>
  );
}

export function Dashboard({ onNewExperiment }: { onNewExperiment: () => void }) {
  const [experiments, setExperiments] = useState<any[]>([]);
  
  useEffect(() => {
    // This assumes the backend has a GET /experiments/ endpoint
    // If not, we fall back to a mock or handle the error gracefully
    api.getExperiments().then(data => {
      if (Array.isArray(data)) {
        setExperiments(data);
      }
    }).catch(e => console.error(e));
  }, []);

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-end">
        <div>
          <h1 className="text-3xl font-bold text-white tracking-tight mb-2">Project Overview</h1>
          <p className="text-white/60">Monitor your active machine learning pipelines and metrics.</p>
        </div>
        <button 
          onClick={onNewExperiment}
          className="bg-blue-600 hover:bg-blue-500 text-white px-5 py-2.5 rounded-xl font-medium transition-all shadow-[0_0_20px_-5px_rgba(37,99,235,0.4)] hover:shadow-[0_0_25px_-5px_rgba(37,99,235,0.6)] active:scale-95">
          New Experiment
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <MetricCard title="Total Datasets" value={1} icon={<Database size={20} />} trendUp={true} />
        <MetricCard title="Active Experiments" value={experiments.length} icon={<Activity size={20} />} trendUp={true} />
        <MetricCard title="Trained Models" value={experiments.length * 2} icon={<BrainCircuit size={20} />} />
        <MetricCard title="Best Accuracy" value="96.0%" icon={<GitMerge size={20} />} trendUp={true} />
      </div>

      <div className="bg-white/5 border border-white/10 rounded-2xl p-6 backdrop-blur-sm min-h-[400px]">
        <div className="flex justify-between items-center mb-6">
          <h2 className="text-xl font-semibold text-white">Recent Experiments Leaderboard</h2>
        </div>
        
        {experiments.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-[300px] text-white/40">
            <LayoutDashboard size={48} className="mb-4 opacity-50" />
            <p>No experiments found. Start a new run to populate the leaderboard.</p>
          </div>
        ) : (
          <table className="w-full text-left">
            <thead>
              <tr className="text-white/60 border-b border-white/10">
                <th className="pb-3">ID</th>
                <th className="pb-3">Name</th>
                <th className="pb-3">Target</th>
                <th className="pb-3">State</th>
              </tr>
            </thead>
            <tbody>
              {experiments.map(exp => (
                <tr key={exp.id} className="border-b border-white/5">
                  <td className="py-4">{exp.id}</td>
                  <td className="py-4 text-white font-medium">{exp.name}</td>
                  <td className="py-4">{exp.target_column}</td>
                  <td className="py-4">
                    <span className="px-3 py-1 bg-white/10 rounded-full text-sm">
                      {exp.state}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
