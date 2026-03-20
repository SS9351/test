import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { Sun, Moon, Droplets, Thermometer, Activity, AlertCircle } from 'lucide-react';
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';

const API_URL = import.meta.env.VITE_API_URL || "https://tank-monitoring-backend.onrender.com/api/status";

function App() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [darkMode, setDarkMode] = useState(true);

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
  }, [darkMode]);

  const fetchData = async () => {
    try {
      setLoading(true);
      const response = await axios.get(API_URL);
      setData(response.data);
      setError(null);
    } catch (err) {
      setError("Failed to fetch data from the server. Ensure the backend is running.");
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000); // update every 10s
    return () => clearInterval(interval);
  }, []);

  const toggleDarkMode = () => {
    setDarkMode(!darkMode);
  };

  return (
    <div className="min-h-screen bg-background text-foreground transition-colors duration-300 p-6 md:p-12 font-sans selection:bg-primary/30">
      <div className="max-w-6xl mx-auto space-y-8">
        
        {/* Header */}
        <header className="flex flex-col md:flex-row items-center justify-between gap-4 backdrop-blur-md bg-card/50 p-6 rounded-2xl border border-border shadow-sm">
          <div className="flex items-center gap-3">
            <div className="p-3 bg-primary/10 rounded-xl text-primary">
              <Droplets size={28} />
            </div>
            <div>
              <h1 className="text-2xl font-bold tracking-tight">Water Level Monitor</h1>
              <p className="text-sm text-muted-foreground">Smart Tank Activity Tracking</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <button 
              onClick={fetchData}
              className="px-4 py-2 bg-secondary text-secondary-foreground rounded-lg text-sm font-medium hover:bg-secondary/80 transition-colors"
            >
              Refresh
            </button>
            <button 
              onClick={toggleDarkMode}
              className="p-2.5 bg-card border border-border rounded-xl hover:bg-accent transition-colors shadow-sm"
              aria-label="Toggle dark mode"
            >
              {darkMode ? <Sun size={20} className="text-yellow-400" /> : <Moon size={20} className="text-slate-700" />}
            </button>
          </div>
        </header>

        {/* Error State */}
        {error && (
          <div className="flex items-center gap-3 p-4 bg-destructive/10 text-destructive border border-destructive/20 rounded-xl">
            <AlertCircle size={20} />
            <p className="font-medium">{error}</p>
          </div>
        )}

        {/* Dashboard Grid */}
        {loading && !data ? (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-32 bg-card rounded-2xl animate-pulse border border-border shadow-sm"></div>
            ))}
          </div>
        ) : data ? (
          <>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {/* Distance Card */}
              <div className="p-6 bg-card rounded-2xl border border-border shadow-sm hover:shadow-md transition-shadow relative overflow-hidden group">
                <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:scale-110 group-hover:opacity-20 transition-all duration-500">
                  <Droplets size={80} className="text-primary" />
                </div>
                <div className="relative z-10">
                  <p className="text-sm font-medium text-muted-foreground uppercase tracking-wider mb-2">Distance</p>
                  <div className="flex items-baseline gap-2">
                    <h2 className="text-5xl font-black text-foreground">{data.current_distance.toFixed(1)}</h2>
                    <span className="text-xl text-muted-foreground font-semibold">cm</span>
                  </div>
                </div>
              </div>

              {/* Temperature Card */}
              <div className="p-6 bg-card rounded-2xl border border-border shadow-sm hover:shadow-md transition-shadow relative overflow-hidden group">
                <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:scale-110 group-hover:opacity-20 transition-all duration-500">
                  <Thermometer size={80} className="text-orange-500" />
                </div>
                <div className="relative z-10">
                  <p className="text-sm font-medium text-muted-foreground uppercase tracking-wider mb-2">Temperature</p>
                  <div className="flex items-baseline gap-2">
                    <h2 className="text-5xl font-black text-foreground">{data.current_temperature.toFixed(1)}</h2>
                    <span className="text-xl text-muted-foreground font-semibold">°C</span>
                  </div>
                </div>
              </div>

              {/* Activity Card */}
              <div className="p-6 bg-primary rounded-2xl border border-primary-foreground/20 shadow-md shadow-primary/20 relative overflow-hidden group">
                <div className="absolute top-0 right-0 p-4 opacity-10 group-hover:scale-110 group-hover:opacity-20 transition-all duration-500 text-primary-foreground">
                  <Activity size={80} />
                </div>
                <div className="relative z-10 flex flex-col h-full justify-between">
                  <p className="text-sm font-medium text-primary-foreground/80 uppercase tracking-wider mb-2">AI Prediction</p>
                  <h2 className="text-3xl font-bold text-primary-foreground leading-tight">
                    {data.predicted_activity}
                  </h2>
                </div>
              </div>
            </div>

            {/* Chart Section */}
            <div className="p-6 bg-card rounded-2xl border border-border shadow-sm">
              <div className="mb-6">
                <h3 className="text-lg font-bold">Historical Distance Level</h3>
                <p className="text-sm text-muted-foreground">Recent changes in water level distance</p>
              </div>
              <div className="h-80 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.historical_data} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                    <defs>
                      <linearGradient id="colorDistance" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="hsl(var(--primary))" stopOpacity={0.3}/>
                        <stop offset="95%" stopColor="hsl(var(--primary))" stopOpacity={0}/>
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="hsl(var(--border))" />
                    <XAxis 
                      dataKey="timestamp" 
                      tickFormatter={(tick) => {
                        const date = new Date(tick);
                        return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
                      }}
                      stroke="hsl(var(--muted-foreground))"
                      fontSize={12}
                      tickMargin={10}
                    />
                    <YAxis 
                      stroke="hsl(var(--muted-foreground))"
                      fontSize={12}
                      tickMargin={10}
                      domain={['auto', 'auto']}
                    />
                    <Tooltip 
                      contentStyle={{ 
                        backgroundColor: 'hsl(var(--card))', 
                        borderColor: 'hsl(var(--border))',
                        borderRadius: '0.5rem',
                        color: 'hsl(var(--foreground))'
                      }}
                      labelFormatter={(label) => new Date(label).toLocaleString()}
                    />
                    <Area 
                      type="monotone" 
                      dataKey="distance" 
                      stroke="hsl(var(--primary))" 
                      strokeWidth={3}
                      fillOpacity={1} 
                      fill="url(#colorDistance)" 
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>
          </>
        ) : null}
      </div>
    </div>
  );
}

export default App;
