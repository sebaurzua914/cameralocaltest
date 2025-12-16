import cv2
from src.config import Config
from src.camera import CameraStream
from src.detector import YOLODetector
from src.zones import ZoneManager
from src.monitor import CashRegisterMonitor
from src.display import FrameAnnotator
from src.transaction_manager import TransactionManager
from src.frame_processor import FrameProcessor

class AppFactory:
    @staticmethod
    def create_app():
        config = Config()
        
        # First create transaction manager
        detector = YOLODetector(config.MODEL_PATH, frame_rate=30, config=config)  # Use default FPS initially
        model_names = detector.model.names
        transaction_manager = TransactionManager(model_names, config, detector)
        
        # Now create camera with transaction manager
        camera = CameraStream(
            config.USERNAME, config.PASSWORD, config.IP, config.PORT, config.CHANNEL,
            use_video_file=config.USE_VIDEO_FILE_FOR_CAMERA, video_path=config.VIDEO_FILE_PATH,
            transaction_manager=transaction_manager
        )

        # Update detector with actual camera FPS
        detector = YOLODetector(config.MODEL_PATH, frame_rate=camera.get_fps(), config=config)
        zone_manager = ZoneManager(model_names, config)
        cash_register_monitor = CashRegisterMonitor(model_names, config.CASH_REGISTER_CLASS_NAME, config)
        annotator = FrameAnnotator(config)
        
        frame_processor = FrameProcessor(
            detector, zone_manager, cash_register_monitor, transaction_manager, annotator, config
        )
        
        return CajeroClienteApp(camera, frame_processor, annotator)

class CajeroClienteApp:
    def __init__(self, camera, frame_processor, annotator):
        self.camera = camera
        self.frame_processor = frame_processor
        self.annotator = annotator

    def run(self):
        try:
            print("Conectando a la cámara...")
            self.camera.connect()
            
            # Calculate delay for proper video playback speed
            import time
            target_fps = self.camera.get_fps()
            frame_delay = 1.0 / target_fps if target_fps > 0 else 1.0 / 30.0
            last_frame_time = time.perf_counter()
            
            print(f"Iniciando reproducción con FPS objetivo: {target_fps:.1f}")
            
            # Create a window with a reasonable size
            window_name = 'DETECCION CLIENTE - CAJERO'
            cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
            cv2.resizeWindow(window_name, 1280, 720)
            
            frame_count = 0
            start_time = time.time()
            
            while True:
                try:
                    # Read frame from camera
                    frame = self.camera.read_frame()
                    if frame is None or frame.size == 0:
                        print("Error: Frame vacío o inválido recibido de la cámara")
                        time.sleep(1)
                        continue
                        
                    # Process frame
                    start_process_time = time.perf_counter()
                    annotated_frame = self.frame_processor.process_frame(frame, self.camera)
                    
                    # Calculate and display FPS
                    frame_count += 1
                    if frame_count % 30 == 0:  # Update FPS every 30 frames
                        elapsed = time.time() - start_time
                        fps = frame_count / elapsed
                        print(f"FPS: {fps:.1f}")
                    
                    # Show the frame
                    if annotated_frame is not None and annotated_frame.size > 0:
                        # Resize the frame for display if needed
                        display_frame = cv2.resize(annotated_frame, (1280, 720)) if annotated_frame.shape[1] > 1280 else annotated_frame
                        cv2.imshow(window_name, display_frame)
                    
                    # Control playback speed for video files
                    if self.camera.use_video_file:
                        process_time = time.perf_counter() - start_process_time
                        sleep_time = max(0, frame_delay - process_time)
                        time.sleep(sleep_time)
                    
                    # Check for 'q' key to quit
                    key = cv2.waitKey(1) & 0xFF
                    if key == ord('q'):
                        print("Saliendo...")
                        break
                        
                except ConnectionError as e:
                    print(f"Error de cámara: {e}. Reintentando conexión...")
                    self.camera.release()
                    time.sleep(2)  # Wait before reconnecting
                    try:
                        self.camera.connect()
                    except Exception as reconnect_error:
                        print(f"Error al reconectar: {reconnect_error}")
                    continue
                    
                except Exception as e:
                    print(f"Error procesando frame: {str(e)}")
                    import traceback
                    traceback.print_exc()
                    time.sleep(1)  # Prevent tight loop on errors
                    continue
                    
        except Exception as e:
            print(f"Error en la aplicación: {str(e)}")
            
        finally:
            self.camera.release()
            cv2.destroyAllWindows()

if __name__ == "__main__":
    app = AppFactory.create_app()
    app.run()
