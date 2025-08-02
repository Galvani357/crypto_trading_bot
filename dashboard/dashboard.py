"""
Dashboard principal du bot de trading
Interface de monitoring et contrôle simplifiée
"""

import asyncio
import time
from typing import Dict, List, Optional, Any
from datetime import datetime
import threading

from utils.logger import get_logger


class Dashboard:
    """
    Dashboard simplifié pour le bot de trading
    Version de base pour monitoring système
    """
    
    def __init__(self):
        self.logger = get_logger(__name__)
        
        # État
        self._running = False
        
        # Données pour monitoring
        self._data_store = {
            "market_data": {},
            "performance_metrics": {},
            "positions": {},
            "system_health": {},
            "logs": []
        }
        
        # Configuration par défaut
        self._config = {
            "host": "127.0.0.1",
            "port": 8050,
            "debug": False,
            "update_interval": 5.0  # secondes
        }
        
        # Lock pour thread safety
        self._lock = threading.RLock()
        
        # Tâche de monitoring
        self._monitor_task: Optional[asyncio.Task] = None
        
    async def start(self):
        """Démarre le dashboard"""
        if self._running:
            self.logger.warning("Dashboard already running")
            return
            
        self.logger.info("Starting dashboard...")
        
        try:
            # Démarre la tâche de monitoring
            self._monitor_task = asyncio.create_task(self._monitor_loop())
            
            self._running = True
            self.logger.info(
                f"Dashboard started - monitoring interface available "
                f"(simplified version without web UI)"
            )
            
        except Exception as e:
            self.logger.error(f"Failed to start dashboard: {e}")
            raise
            
    async def stop(self):
        """Arrête le dashboard"""
        if not self._running:
            return
            
        self.logger.info("Stopping dashboard...")
        
        try:
            self._running = False
            
            # Annule la tâche de monitoring
            if self._monitor_task:
                self._monitor_task.cancel()
                try:
                    await self._monitor_task
                except asyncio.CancelledError:
                    pass
                    
            self.logger.info("Dashboard stopped")
            
        except Exception as e:
            self.logger.error(f"Error stopping dashboard: {e}")
            
    async def _monitor_loop(self):
        """Boucle de monitoring principal"""
        while self._running:
            try:
                # Met à jour les métriques système
                await self._update_system_metrics()
                
                # Log un résumé périodique
                await self._log_system_summary()
                
                # Attend avant la prochaine itération
                await asyncio.sleep(self._config["update_interval"])
                
            except Exception as e:
                self.logger.error(f"Error in dashboard monitor loop: {e}")
                await asyncio.sleep(10)
                
    async def _update_system_metrics(self):
        """Met à jour les métriques système"""
        try:
            import psutil
            
            with self._lock:
                # Métriques système
                self._data_store["system_health"] = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "cpu_percent": psutil.cpu_percent(),
                    "memory_percent": psutil.virtual_memory().percent,
                    "memory_mb": psutil.virtual_memory().used / 1024 / 1024,
                    "disk_percent": psutil.disk_usage('/').percent if hasattr(psutil.disk_usage('/'), 'percent') else 0
                }
                
        except ImportError:
            # psutil pas installé, utilise des valeurs par défaut
            with self._lock:
                self._data_store["system_health"] = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "cpu_percent": 0.0,
                    "memory_percent": 0.0,
                    "memory_mb": 0.0,
                    "disk_percent": 0.0
                }
        except Exception as e:
            self.logger.error(f"Error updating system metrics: {e}")
            
    async def _log_system_summary(self):
        """Log un résumé du système"""
        try:
            with self._lock:
                health = self._data_store["system_health"]
                positions_count = len(self._data_store["positions"])
                symbols_count = len(self._data_store["market_data"])
                
            # Log toutes les 10 itérations (environ 50 secondes par défaut)
            if int(time.time()) % 50 == 0:
                self.logger.info(
                    f"System Status - CPU: {health.get('cpu_percent', 0):.1f}%, "
                    f"Memory: {health.get('memory_mb', 0):.0f}MB, "
                    f"Positions: {positions_count}, Symbols: {symbols_count}"
                )
                
        except Exception as e:
            self.logger.error(f"Error logging system summary: {e}")
            
    # === MÉTHODES POUR MISE À JOUR DES DONNÉES ===
    
    def update_market_data(self, symbol: str, data: Dict[str, Any]):
        """Met à jour les données de marché"""
        try:
            with self._lock:
                if symbol not in self._data_store["market_data"]:
                    self._data_store["market_data"][symbol] = []
                    
                # Ajoute les nouvelles données
                entry = {
                    "timestamp": datetime.utcnow().isoformat(),
                    **data
                }
                
                self._data_store["market_data"][symbol].append(entry)
                
                # Limite les données (garde les 100 dernières)
                if len(self._data_store["market_data"][symbol]) > 100:
                    self._data_store["market_data"][symbol] = \
                        self._data_store["market_data"][symbol][-100:]
                        
        except Exception as e:
            self.logger.error(f"Error updating market data for {symbol}: {e}")
            
    def update_performance_metrics(self, metrics: Dict[str, Any]):
        """Met à jour les métriques de performance"""
        try:
            with self._lock:
                self._data_store["performance_metrics"] = {
                    "timestamp": datetime.utcnow().isoformat(),
                    **metrics
                }
                
        except Exception as e:
            self.logger.error(f"Error updating performance metrics: {e}")
            
    def update_position(self, symbol: str, position_data: Dict[str, Any]):
        """Met à jour une position"""
        try:
            with self._lock:
                self._data_store["positions"][symbol] = {
                    "timestamp": datetime.utcnow().isoformat(),
                    **position_data
                }
                
        except Exception as e:
            self.logger.error(f"Error updating position for {symbol}: {e}")
            
    def remove_position(self, symbol: str):
        """Supprime une position fermée"""
        try:
            with self._lock:
                if symbol in self._data_store["positions"]:
                    del self._data_store["positions"][symbol]
                    
        except Exception as e:
            self.logger.error(f"Error removing position for {symbol}: {e}")
            
    def add_log_entry(self, level: str, message: str, source: str = "system"):
        """Ajoute une entrée de log"""
        try:
            with self._lock:
                entry = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "level": level,
                    "message": message,
                    "source": source
                }
                
                self._data_store["logs"].append(entry)
                
                # Limite les logs (garde les 200 derniers)
                if len(self._data_store["logs"]) > 200:
                    self._data_store["logs"] = self._data_store["logs"][-200:]
                    
        except Exception as e:
            self.logger.error(f"Error adding log entry: {e}")
            
    # === MÉTHODES D'ACCÈS AUX DONNÉES ===
    
    def get_system_health(self) -> Dict[str, Any]:
        """Récupère les métriques de santé système"""
        with self._lock:
            return self._data_store["system_health"].copy()
            
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Récupère les métriques de performance"""
        with self._lock:
            return self._data_store["performance_metrics"].copy()
            
    def get_positions(self) -> Dict[str, Any]:
        """Récupère toutes les positions"""
        with self._lock:
            return self._data_store["positions"].copy()
            
    def get_market_data(self, symbol: str = None) -> Any:
        """Récupère les données de marché"""
        with self._lock:
            if symbol:
                return self._data_store["market_data"].get(symbol, [])
            else:
                return self._data_store["market_data"].copy()
                
    def get_recent_logs(self, count: int = 50) -> List[Dict[str, Any]]:
        """Récupère les logs récents"""
        with self._lock:
            return self._data_store["logs"][-count:]
            
    def get_dashboard_summary(self) -> Dict[str, Any]:
        """Récupère un résumé complet du dashboard"""
        with self._lock:
            return {
                "running": self._running,
                "system_health": self._data_store["system_health"],
                "performance_metrics": self._data_store["performance_metrics"],
                "positions_count": len(self._data_store["positions"]),
                "symbols_tracked": len(self._data_store["market_data"]),
                "recent_logs_count": len(self._data_store["logs"]),
                "last_update": datetime.utcnow().isoformat()
            }
            
    # === MÉTHODES UTILITAIRES ===
    
    def configure(self, config: Dict[str, Any]):
        """Configure le dashboard"""
        self._config.update(config)
        self.logger.info(f"Dashboard configured: {config}")
        
    def is_running(self) -> bool:
        """Vérifie si le dashboard fonctionne"""
        return self._running
        
    def get_status(self) -> Dict[str, Any]:
        """Récupère le statut du dashboard"""
        return {
            "running": self._running,
            "config": self._config,
            "data_store_size": {
                "market_data": len(self._data_store["market_data"]),
                "positions": len(self._data_store["positions"]),
                "logs": len(self._data_store["logs"])
            }
        }


# Classe compatibilité pour l'import dans bot_engine
class TradingDashboard(Dashboard):
    """Alias pour compatibilité"""
    pass
