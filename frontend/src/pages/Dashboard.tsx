import { useEffect } from 'react';
import { Bot, MessageSquare, Users, Activity, TrendingUp, Clock } from 'lucide-react';
import { useAgentStore } from '@/stores/agentStore';

export default function Dashboard() {
  const { metrics, fetchMetrics, agents, fetchAgents } = useAgentStore();

  useEffect(() => {
    fetchMetrics();
    fetchAgents();
  }, []);

  const statCards = [
    { label: 'Total de Agentes', value: metrics?.total_agents ?? 0, icon: Bot, color: 'text-primary-500' },
    { label: 'Agentes Ativos', value: metrics?.active_agents ?? 0, icon: Activity, color: 'text-green-500' },
    { label: 'Conversas Hoje', value: metrics?.total_conversations_today ?? 0, icon: MessageSquare, color: 'text-blue-500' },
    { label: 'Mensagens Hoje', value: metrics?.total_messages_today ?? 0, icon: Users, color: 'text-purple-500' },
  ];

  const recentAgents = agents.slice(0, 5);

  return (
    <div className="p-8">
      <div className="mb-8">
        <h1 className="text-3xl font-bold mb-2">Dashboard</h1>
        <p className="text-gray-400">Visão geral dos seus agentes de IA</p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        {statCards.map((stat) => (
          <div key={stat.label} className="card">
            <div className="flex items-center justify-between mb-4">
              <span className="text-gray-400 text-sm">{stat.label}</span>
              <stat.icon className={`w-5 h-5 ${stat.color}`} />
            </div>
            <div className="text-3xl font-bold">{stat.value}</div>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Agents */}
        <div className="card">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <Bot className="w-5 h-5 text-primary-500" />
            Agentes Recentes
          </h2>
          {recentAgents.length === 0 ? (
            <p className="text-gray-500">Nenhum agente criado ainda.</p>
          ) : (
            <div className="space-y-3">
              {recentAgents.map((agent) => (
                <div
                  key={agent.id}
                  className="flex items-center justify-between p-3 bg-dark-300 rounded-lg"
                >
                  <div>
                    <div className="font-medium">{agent.name}</div>
                    <div className="text-sm text-gray-400">{agent.niche}</div>
                  </div>
                  <span className={`px-2 py-1 rounded text-xs ${
                    agent.status === 'active' ? 'bg-green-500/20 text-green-400' : 'bg-gray-500/20 text-gray-400'
                  }`}>
                    {agent.status === 'active' ? 'Ativo' : 'Inativo'}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Performance */}
        <div className="card">
          <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-green-500" />
            Performance
          </h2>
          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-sm mb-1">
                <span className="text-gray-400">Tempo Médio de Resposta</span>
                <span>{metrics?.avg_response_time_ms.toFixed(0) ?? 0}ms</span>
              </div>
              <div className="h-2 bg-dark-300 rounded-full overflow-hidden">
                <div
                  className="h-full bg-primary-500 rounded-full"
                  style={{ width: `${Math.min(100, (metrics?.avg_response_time_ms ?? 0) / 50)}%` }}
                />
              </div>
            </div>
            <div className="pt-4 border-t border-gray-700">
              <div className="flex items-center gap-2 text-sm text-gray-400">
                <Clock className="w-4 h-4" />
                Última atualização: agora
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
