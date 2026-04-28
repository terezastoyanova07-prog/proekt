import pydivert
import threading
import random
import time

class SimulationEngine:
    """Двигател за мрежова симулация."""
    def __init__(self, callbacks):
        """Инициализация на двигател с обратно извикване."""
        self.callbacks = callbacks
        self.is_running = False
        self.handle = None
        self.interceptor_thread = None
        
        self.total_packets = 0
        self.dropped_packets = 0
        self.delayed_packets = 0
        self.corrupted_packets = 0

    def start(self, filter_str, config_provider, selected_interface_name):
        """Стартира симулацията с филтър и конфигурация."""
        if self.is_running:
            return

        self.is_running = True
        self.callbacks.set_status("🟢 РАБОТИ", True)
        
        self.interceptor_thread = threading.Thread(
            target=self._interceptor_loop, 
            args=(filter_str, config_provider, selected_interface_name), 
            daemon=True
        )
        self.interceptor_thread.start()

    def stop(self):
        """Спира симулацията."""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.handle:
            try:
                self.handle.close()
            except Exception:
                pass
            self.handle = None
        
        self.callbacks.set_status("🔴 СПРЯНО", False)

    def reset_stats(self):
        """Нулира статистиката."""
        self.total_packets = 0
        self.dropped_packets = 0
        self.delayed_packets = 0
        self.corrupted_packets = 0
        self.callbacks.update_stats(0, 0, 0, 0)

    def _interceptor_loop(self, filter_str, config_provider, interface_name):
        try:
            self.callbacks.log(f"Филтър активиран за: {interface_name}")
            
            with pydivert.WinDivert(filter_str, layer=pydivert.Layer.NETWORK) as handle:
                self.handle = handle
                self.callbacks.log("Прихващането активирано успешно!")
                
                # Лог на началната конфигурация
                cfg = config_provider()
                self.callbacks.log("=" * 50)
                self.callbacks.log("СИМУЛАЦИЯТА Е СТАРТИРАНА")
                self.callbacks.log(f"Packet Loss: {cfg.get('packet_loss', 0)}%")
                self.callbacks.log(f"Data Corruption: {cfg.get('corruption', 0)}%")
                self.callbacks.log(f"Latency: {cfg.get('latency', 0)}ms ± {cfg.get('jitter', 0)}ms")
                self.callbacks.log("=" * 50)

                while self.is_running:
                    try:
                        packet = handle.recv()
                        if not self.is_running:
                            break
                        self._process_packet(handle, packet, config_provider)
                    except Exception as e:
                        if self.is_running:
                            msg = str(e)
                            if "WinError 6" not in msg and "WinError 995" not in msg:
                                self.callbacks.log(f"Грешка при обработка: {msg}")
                        break
        
        except Exception as e:
            if self.is_running:
                self.callbacks.log(f"Критична грешка: {str(e)}")
                self.callbacks.set_status(f"ГРЕШКА: {str(e)[:20]}...", False)
            self.is_running = False
            self.callbacks.set_status("🔴 СПРЯНО", False)
        finally:
            self.handle = None
            self.is_running = False
            self.callbacks.log("-" * 50)
            self.callbacks.log("СИМУЛАЦИЯТА Е СПРЯНА")
            self.callbacks.log("-" * 50)

    @staticmethod
    def get_proto_name(p):
        try:
            if p.tcp: return "TCP"
            if p.udp: return "UDP"
            if p.icmp: return "ICMP"
        except Exception:
            pass
        return "Други"

    def _should_process_packet(self, packet, ip_filter):
        if not ip_filter:
            return True
        try:
            src_ip = str(packet.src_addr)
            dst_ip = str(packet.dst_addr)
            return ip_filter == src_ip or ip_filter == dst_ip
        except Exception:
            return True

    def _process_packet(self, handle, packet, config_provider):
        self.total_packets += 1
        
        # Актуална конфигурация
        cfg = config_provider()
        
        # Обновяване на статистиката
        self.callbacks.update_stats(
            self.total_packets, self.dropped_packets, 
            self.delayed_packets, self.corrupted_packets
        )
        
        if not self._should_process_packet(packet, cfg.get('ip_filter', '')):
            handle.send(packet)
            return
        
        # Загуба на пакети
        loss_chance = cfg.get('packet_loss', 0)
        if loss_chance > 0 and random.uniform(0, 100) < loss_chance:
            self.dropped_packets += 1
            self.callbacks.update_stats(
                self.total_packets, self.dropped_packets, 
                self.delayed_packets, self.corrupted_packets
            )
            self.callbacks.log(f"❌ ИЗПУСНАТ: {packet.src_addr}:{packet.src_port} -> {packet.dst_addr}:{packet.dst_port} ({self.get_proto_name(packet)})")
            return

        # Повреда на данни
        corr_chance = cfg.get('corruption', 0)
        if corr_chance > 0 and random.uniform(0, 100) < corr_chance:
            if packet.payload:
                self.corrupted_packets += 1
                self.callbacks.update_stats(
                    self.total_packets, self.dropped_packets, 
                    self.delayed_packets, self.corrupted_packets
                )
                
                payload = bytearray(packet.payload)
                if len(payload) > 0:
                    idx = random.randint(0, len(payload) - 1)
                    old_val = payload[idx]
                    payload[idx] = (payload[idx] + random.randint(1, 255)) % 256
                    packet.payload = bytes(payload)
                    
                    self.callbacks.log(f"☣️ ПОВРЕДЕН: {packet.src_addr}:{packet.src_port} -> {packet.dst_addr}:{packet.dst_port} (Байт {idx}: {old_val} -> {payload[idx]})")

        # Закъснение и Jitter
        base_latency = cfg.get('latency', 0)
        jitter = cfg.get('jitter', 0)
        
        if base_latency > 0 or jitter > 0:
            delay = base_latency
            if jitter > 0:
                delay += random.randint(-jitter, jitter)
            delay = max(0, delay)
            
            if delay > 0:
                self.delayed_packets += 1
                self.callbacks.update_stats(
                    self.total_packets, self.dropped_packets, 
                    self.delayed_packets, self.corrupted_packets
                )
                self.callbacks.log(f"⏱ ЗАБАВЕН: {packet.src_addr}:{packet.src_port} -> {packet.dst_addr}:{packet.dst_port} с {delay}ms ({self.get_proto_name(packet)})")
                
                def delayed_send():
                    time.sleep(delay / 1000.0)
                    try:
                        handle.send(packet)
                    except Exception:
                        pass
                
                threading.Thread(target=delayed_send, daemon=True).start()
                return

        handle.send(packet)
