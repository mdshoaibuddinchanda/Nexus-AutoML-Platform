import { useState } from 'react';
import { Dashboard } from './components/Dashboard';
import { Timeline } from './components/Timeline';
import { Activity, Database, Terminal, Layout, Menu, X, UploadCloud } from 'lucide-react';
import { api } from './api';

function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [currentTab, setCurrentTab] = useState<'dashboard' | 'timeline' | 'datasets'>('dashboard');
  const [showNewExp, setShowNewExp] = useState(false);
  const allAlgorithms = ["LightGBM", "XGBoost", "RandomForest", "SVC", "LogisticRegression", "DecisionTree", "KNeighbors", "AdaBoost", "GradientBoosting", "ExtraTrees", "GaussianNB", "MLP"];
  const [selectedAlgorithms, setSelectedAlgorithms] = useState<string[]>(["LightGBM", "RandomForest"]);
  
  const toggleAlgo = (algo: string) => {
    setSelectedAlgorithms(prev => 
      prev.includes(algo) ? prev.filter(a => a !== algo) : [...prev, algo]
    );
  };

  const handleRunExperiment = async () => {
    if (selectedAlgorithms.length === 0) return alert("Select at least one algorithm");
    try {
      await api.runExperiment(1, selectedAlgorithms);
      setShowNewExp(false);
      setCurrentTab('timeline'); // Switch to timeline to watch it!
    } catch (e) {
      console.error(e);
      alert("Failed to start experiment");
    }
  };

  return (
    <div className="min-h-screen bg-[#0A0A0A] text-white selection:bg-blue-500/30">
      {/* Background gradients */}
      <div className="fixed inset-0 z-0 overflow-hidden pointer-events-none">
        <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] rounded-full bg-blue-600/20 blur-[120px]" />
        <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] rounded-full bg-indigo-600/20 blur-[120px]" />
      </div>

      {/* Sidebar Navigation */}
      <nav className={`fixed inset-y-0 left-0 z-50 w-64 bg-[#0F0F0F] border-r border-white/5 transform transition-transform duration-300 ease-in-out ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'} lg:translate-x-0`}>
        <div className="flex items-center justify-between p-6">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-blue-500 to-indigo-600 flex items-center justify-center shadow-[0_0_15px_-3px_rgba(59,130,246,0.5)]">
              <Terminal size={18} className="text-white" />
            </div>
            <span className="text-xl font-bold tracking-tight">EvalHub</span>
          </div>
          <button onClick={() => setSidebarOpen(false)} className="lg:hidden text-white/50 hover:text-white">
            <X size={20} />
          </button>
        </div>

        <div className="px-4 py-2 space-y-1">
          <button onClick={() => setCurrentTab('dashboard')} className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl transition-all ${currentTab === 'dashboard' ? 'bg-white/10 text-white font-medium' : 'text-white/60 hover:bg-white/5 hover:text-white'}`}>
            <Layout size={18} /> Dashboard
          </button>
          <button onClick={() => setCurrentTab('timeline')} className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl transition-all ${currentTab === 'timeline' ? 'bg-white/10 text-white font-medium' : 'text-white/60 hover:bg-white/5 hover:text-white'}`}>
            <Activity size={18} /> Execution Timeline
          </button>
          <button onClick={() => setCurrentTab('datasets')} className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-xl transition-all ${currentTab === 'datasets' ? 'bg-white/10 text-white font-medium' : 'text-white/60 hover:bg-white/5 hover:text-white'}`}>
            <Database size={18} /> Datasets
          </button>
        </div>
      </nav>

      {/* Main Content */}
      <main className="relative z-10 lg:pl-64 flex flex-col min-h-screen">
        <header className="flex items-center justify-between p-6 lg:px-10 border-b border-white/5 backdrop-blur-md sticky top-0 z-40">
          <button onClick={() => setSidebarOpen(true)} className="lg:hidden text-white/60 hover:text-white">
            <Menu size={24} />
          </button>
          <div className="flex-1" />
          <div className="flex items-center gap-4">
            <div className="w-8 h-8 rounded-full bg-white/10 border border-white/20 flex items-center justify-center">
              <span className="text-sm font-medium">JD</span>
            </div>
          </div>
        </header>

        <div className="flex-1 p-6 lg:p-10 max-w-7xl mx-auto w-full">
          {currentTab === 'dashboard' && <Dashboard onNewExperiment={() => setShowNewExp(true)} />}
          {currentTab === 'timeline' && <Timeline />}
          {currentTab === 'datasets' && (
            <div>
              <h2 className="text-2xl font-bold mb-6">Datasets</h2>
              <div className="border-2 border-dashed border-white/20 rounded-2xl p-10 flex flex-col items-center justify-center bg-white/5 hover:bg-white/10 transition-all cursor-pointer">
                <UploadCloud size={48} className="text-blue-400 mb-4" />
                <h3 className="text-xl font-medium mb-2">Upload a new dataset</h3>
                <p className="text-white/50 mb-6 text-center">Drag and drop your CSV file here, or click to browse.</p>
                <button className="bg-white/10 px-6 py-2 rounded-lg font-medium hover:bg-white/20">Browse Files</button>
              </div>
            </div>
          )}
        </div>
      </main>

      {/* New Experiment Modal */}
      {showNewExp && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm">
          <div className="bg-[#151515] border border-white/10 p-8 rounded-2xl w-full max-w-md shadow-2xl">
            <h2 className="text-2xl font-bold mb-6">Start New Experiment</h2>
            
            <div className="space-y-4 mb-8">
              <div>
                <label className="block text-sm text-white/60 mb-2">Select Dataset</label>
                <select className="w-full bg-black border border-white/10 rounded-lg p-3 outline-none focus:border-blue-500">
                  <option value="1">demo_iris.csv</option>
                </select>
              </div>
              
              <div>
                <label className="block text-sm text-white/60 mb-2">Algorithms</label>
                <div className="space-y-2 max-h-48 overflow-y-auto">
                  {allAlgorithms.map(algo => (
                    <label key={algo} className="flex items-center gap-3 bg-white/5 p-3 rounded-lg border border-white/5 cursor-pointer hover:bg-white/10">
                      <input 
                        type="checkbox" 
                        checked={selectedAlgorithms.includes(algo)}
                        onChange={() => toggleAlgo(algo)}
                        className="accent-blue-500 w-4 h-4" 
                      />
                      <span>{algo}</span>
                    </label>
                  ))}
                </div>
              </div>
            </div>

            <div className="flex gap-4">
              <button 
                onClick={() => setShowNewExp(false)}
                className="flex-1 bg-white/5 hover:bg-white/10 py-3 rounded-xl font-medium transition-all"
              >
                Cancel
              </button>
              <button 
                onClick={handleRunExperiment}
                className="flex-1 bg-blue-600 hover:bg-blue-500 py-3 rounded-xl font-medium transition-all shadow-lg shadow-blue-500/20"
              >
                Start Training
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
