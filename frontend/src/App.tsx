import { useState, useEffect } from 'react';
import { Link, Routes, Route } from 'react-router-dom';
import { Bot, MessageSquare, Database, Plug, Settings, Activity } from 'lucide-react';
import Dashboard from '@/pages/Dashboard';
import Agents from '@/pages/Agents';
import AgentEditor from '@/pages/AgentEditor';
import Conversations from '@/pages/Conversations';
import KnowledgeBase from '@/pages/KnowledgeBase';
import Integrations from '@/pages/Integrations';
import SettingsPage from '@/pages/Settings';

function App() {
  const [sidebarOpen, setSidebarOpen] = useState(true);

  const navItems = [
    { path: '/', icon: Activity, label: 'Dashboard' },
    { path: '/agents', icon: Bot, label: 'Agentes' },
    { path: '/conversations', icon: MessageSquare, label: 'Conversas' },
    { path: '/knowledge', icon: Database, label: 'Conhecimento' },
    { path: '/integrations', icon: Plug, label: 'Integrações' },
    { path: '/settings', icon: Settings, label: 'Configurações' },
  ];

  return (
    <div className="flex h-screen bg-dark-400">
      {/* Sidebar */}
      <aside className={`${sidebarOpen ? 'w-64' : 'w-20'} bg-dark-300 border-r border-gray-700 flex flex-col transition-all duration-300`}>
        {/* Logo */}
        <div className="h-16 flex items-center px-4 border-b border-gray-700">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-primary-600 rounded-lg flex items-center justify-center">
              <Bot className="w-6 h-6 text-white" />
            </div>
            {sidebarOpen && (
              <span className="font-bold text-xl">Nexus</span>
            )}
          </div>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-2">
          {navItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className="flex items-center gap-3 px-4 py-3 rounded-lg hover:bg-dark-200 text-gray-300 hover:text-white transition-colors"
            >
              <item.icon className="w-5 h-5 flex-shrink-0" />
              {sidebarOpen && <span>{item.label}</span>}
            </Link>
          ))}
        </nav>

        {/* Toggle Button */}
        <div className="p-4 border-t border-gray-700">
          <button
            onClick={() => setSidebarOpen(!sidebarOpen)}
            className="w-full px-4 py-2 rounded-lg bg-dark-200 hover:bg-dark-100 text-gray-400 hover:text-white transition-colors"
          >
            {sidebarOpen ? '←' : '→'}
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-1 overflow-auto">
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/agents" element={<Agents />} />
          <Route path="/agents/new" element={<AgentEditor />} />
          <Route path="/agents/:id" element={<AgentEditor />} />
          <Route path="/conversations" element={<Conversations />} />
          <Route path="/knowledge" element={<KnowledgeBase />} />
          <Route path="/integrations" element={<Integrations />} />
          <Route path="/settings" element={<SettingsPage />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
