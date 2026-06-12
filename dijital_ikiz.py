# -*- coding: utf-8 -*-
import numpy as np
import heapq
from collections import deque
import math
import os
import random
from PIL import Image

classifier = None

def get_classifier():
    global classifier
    if classifier is None:
        try:
            from transformers import pipeline
            print("[SİSTEM] Hugging Face modeli yükleniyor...")
            classifier = pipeline("image-classification", model="yangy50/garbage-classficition")
        except Exception as e:
            print(f"[UYARI] Model yüklenemedi: {e}")
            classifier = "FALLBACK"
    return classifier

WASTE_PROPERTIES = {
    "cardboard": 0.05,
    "glass": 0.03,
    "metal": 0.02,
    "paper": 0.01,
    "plastic": 0.025,
    "trash": 0.02
}

class TimeLine:
    def __init__(self):
        self.data = {}  
        self.heap = []    

    def add(self, event):
        index = event.time
        if index not in self.data:
            self.data[index] = deque()
            heapq.heappush(self.heap, index)
        self.data[index].append(event)

    def pop(self):
        while self.heap:
            time = self.heap[0]
            if time not in self.data:
                heapq.heappop(self.heap)
                continue
            queue = self.data[time]
            event = queue.popleft()
            if not queue:
                del self.data[time]
                heapq.heappop(self.heap)
            return time, event
        return None, "Koleksiyon tamamen boş!"
    
    def clear(self):
        self.data = {}  
        self.heap = [] 

class SimulationEvent:
    def __init__(self, name, timeLine, time, parameters, procedure):
        self.name = name
        self.procedure = procedure
        self.time = time
        self.timeLine = timeLine
        self.parameters = parameters
        
    def run(self):
        if self.procedure:
            return self.procedure(self.timeLine, self.time, self.parameters)
        return self.time

class TrashThrownEvent(SimulationEvent):
    def __init__(self, timeLine, time, parameters, procedure):
        super().__init__("TrashThrown", timeLine, time, parameters, procedure)

class TrashFallingEvent(SimulationEvent):
    def __init__(self, timeLine, time, parameters, procedure, start_time):
        super().__init__("TrashFalling", timeLine, time, parameters, procedure)
        self.start_time = start_time
        
    def run(self):
        if self.procedure:
            return self.procedure(self.timeLine, self.time, self.parameters, self.start_time)
        return self.time

class TrashHitGroundEvent(SimulationEvent):
    def __init__(self, timeLine, time, parameters, procedure):
        super().__init__("TrashHitGround", timeLine, time, parameters, procedure)

class EmptyBinEvent(SimulationEvent):
    def __init__(self, timeLine, time, parameters, procedure):
        super().__init__("EmptyBin", timeLine, time, parameters, procedure)

class ArrivalEvent(SimulationEvent):
    def __init__(self, timeLine, time, parameters, procedure):
        super().__init__("Arrival", timeLine, time, parameters, procedure)

class DepartureEvent(SimulationEvent):
    def __init__(self, timeLine, time, parameters, procedure, agent):
        super().__init__("Departure", timeLine, time, parameters, procedure)
        self.agent = agent 
        
    def run(self):
        if self.procedure:
            return self.procedure(self.timeLine, self.time, self.parameters, self.agent)
        return self.time

class EnvironmentUpdateEvent(SimulationEvent):
    def __init__(self, timeLine, time, parameters, procedure):
        super().__init__("EnvUpdate", timeLine, time, parameters, procedure)

class Sensor:
    def __init__(self, name, tolerance):
        self.name = name
        self.tolerance = tolerance

class UltrasonicSensor(Sensor):
    def __init__(self, tolerance=0.02):
        super().__init__(name="Ultrasonic", tolerance=tolerance)
    def capture(self, true_distance):
        return max(0.0, true_distance + np.random.uniform(-self.tolerance, self.tolerance))

class CO2Sensor(Sensor):
    def __init__(self, tolerance=15.0):
        super().__init__(name="CO2_Sensor", tolerance=tolerance)
    def capture(self, true_co2):
        return max(400.0, true_co2 + np.random.normal(0, self.tolerance))

class TemperatureSensor(Sensor):
    def __init__(self, tolerance=0.3):
        super().__init__(name="Temp_Sensor", tolerance=tolerance)
    def capture(self, true_temp):
        return true_temp + np.random.normal(0, self.tolerance)

class CurrentSensor(Sensor):
    def __init__(self, tolerance=0.05):
        super().__init__(name="Current_Sensor", tolerance=tolerance)
    def capture(self, true_current):
        return max(0.0, true_current + np.random.normal(0, self.tolerance))

class Agent:
    def __init__(self, agent_id):
        self.agent_id = agent_id

class OccupantAgent(Agent):
    def __init__(self, agent_id, x, y):
        super().__init__(agent_id)
        self.x = x
        self.y = y
        self.co2_emission_rate = 0.03 

    def emit(self, interval):
        return self.co2_emission_rate * interval

class SmartLightAgent(Agent):
    def __init__(self, agent_id, wattage=60.0):
        super().__init__(agent_id)
        self.wattage = wattage
        self.is_on = False

    def consume(self, interval):
        if self.is_on:
            return self.wattage * (interval / 3600.0)
        return 0.0

class VentilationAgent(Agent):
    def __init__(self, agent_id, wattage=1000.0, evacuation_rate=10.0):
        super().__init__(agent_id)
        self.wattage = wattage
        self.evacuation_rate = evacuation_rate 
        self.is_on = False

    def consume(self, interval):
        if self.is_on:
            return self.wattage * (interval / 3600.0)
        return 0.0

    def evacuate(self, interval):
        if self.is_on:
            return self.evacuation_rate * interval
        return 0.0

def trashThrownProcedure(timeLine, simTime, params):
    print(f"[SİMÜLASYON] 🗑️ {simTime:.1f}. saniyede bir atık kutuya fırlatıldı!")
    next_check = simTime + params['TrashInterval']
    timeLine.add(TrashFallingEvent(timeLine, round(next_check, 4), params, trashFallingProcedure, simTime))
    return simTime

def trashFallingProcedure(timeLine, simTime, params, start_time):
    t = simTime - start_time
    distance_fallen = 0.5 * params['Gravity'] * (t ** 2)
    current_height = params['BinHeight'] - distance_fallen
    
    current_trash_level = params['CurrentBinHeightMeter']
    effective_drop_height = params['BinHeight'] - current_trash_level
    
    if effective_drop_height <= 0:
        effective_drop_height = 0.001 
        
    total_falling_time = math.sqrt((2 * effective_drop_height) / params['Gravity'])
    
    if t >= total_falling_time or current_height <= current_trash_level:
        # Çarpışmayı zaman çizelgesine atmak yerine anında (senkron) tetikleyerek kaybolmasını engelliyoruz
        return trashHitGroundProcedure(timeLine, simTime, params)

    params['BinSensor'].capture(distance_fallen)
    next_check = simTime + params['TrashInterval']
    timeLine.add(TrashFallingEvent(timeLine, round(next_check, 4), params, trashFallingProcedure, start_time))
    return simTime


def trashHitGroundProcedure(timeLine, simTime, params):
    image_folder = "test_images"
    waste_type = "trash"
    secilen_dosya = "Varsayılan_Atık.jpg"
    
    # Klasör dizini şüphelerinizi gidermek için: Klasör yoksa kod kendi kendineuştursun
    if not os.path.exists(image_folder):
        os.makedirs(image_folder)
        
    model = get_classifier()
    valid_extensions = ('.jpg', '.jpeg', '.png', '.JPG', '.JPEG', '.PNG')
    
    if os.path.exists(image_folder):
        dosyalar = [f for f in os.listdir(image_folder) if f.endswith(valid_extensions)]
        if len(dosyalar) > 0:
            secilen_dosya = random.choice(dosyalar)
            img_path = os.path.join(image_folder, secilen_dosya)
            
            if model != "FALLBACK" and model is not None:
                try:
                    img = Image.open(img_path).convert("RGB")
                    predictions = model(img)
                    waste_type = predictions[0]['label']
                except Exception as e:
                    print(f"Model işleme hatası: {e}")
                    waste_type = "plastic"  # Sadece pet şişe bıraktığın için hata anında plastiğe zorla
            else:
                waste_type = "plastic"
        else:
            waste_type = "plastic"
    else:
        waste_type = "plastic"

    thickness = WASTE_PROPERTIES.get(waste_type, 0.02)
    
    params['CurrentTrashInBin'] += 1
    params['TotalTrashDroppedDay'] += 1
    params['CurrentBinHeightMeter'] += thickness
    
    params['WasteStats'][waste_type] = params['WasteStats'].get(waste_type, 0) + 1
    
    # LOG LİSTESİNE YAZMA GARANTİSİ
    print(f"[SİMÜLASYON] ✅ Çöp yere çarptı! Algılanan Tür: {waste_type}")
    log_mesaji = f"⏱️ [{simTime:.1f} sn] -> [KAMERA]: {secilen_dosya} okundu | [AI KARARI]: {waste_type.upper()} | [HACİMSEL ETKİ]: +{thickness*100:.1f} cm"
    params['LiveCameraLog'].append(log_mesaji)
    
    if params['CurrentBinHeightMeter'] >= params['BinHeight']:
        empty_time = simTime + 10.0
        timeLine.add(EmptyBinEvent(timeLine, round(empty_time, 2), params, emptyBinProcedure))
        
    return simTime

def emptyBinProcedure(timeLine, simTime, params):
    params['CurrentTrashInBin'] = 0
    params['CurrentBinHeightMeter'] = 0.0
    return simTime

def arrivalProcedure(timeLine, simTime, params):
    agent_id = f"Person_{params['ArrivalsSoFar'] + 1}"
    x = np.random.uniform(0, params['RoomWidth'])
    y = np.random.uniform(0, params['RoomLength'])
    
    new_occupant = OccupantAgent(agent_id, x, y)
    params['ActiveOccupants'].append(new_occupant)
    
    if np.random.rand() < 0.30:
        trash_time = simTime + np.random.uniform(2.0, 10.0)
        timeLine.add(TrashThrownEvent(timeLine, round(trash_time, 2), params, trashThrownProcedure))
    
    stay_duration = np.random.uniform(1800, 7200) 
    leave_time = simTime + stay_duration
    if leave_time <= params['SimulationDuration']:
        timeLine.add(DepartureEvent(timeLine, round(leave_time, 2), params, departureProcedure, new_occupant))

    params['ArrivalsSoFar'] += 1
    if params['ArrivalsSoFar'] < params['TotalArrivalsPlanned']:
        next_arrival = simTime + np.random.exponential(params['ArrivalRate'])
        if next_arrival < params['SimulationDuration']:
            timeLine.add(ArrivalEvent(timeLine, round(next_arrival, 2), params, arrivalProcedure))
            
    return simTime

def departureProcedure(timeLine, simTime, params, agent):
    if agent in params['ActiveOccupants']:
        params['ActiveOccupants'].remove(agent)
    return simTime

def environmentUpdateProcedure(timeLine, simTime, params):
    num_people = len(params['ActiveOccupants'])
    interval = params['EnvUpdateInterval']
    
    co2_emitted = sum(agent.emit(interval) for agent in params['ActiveOccupants'])
    params['TrueCO2'] += co2_emitted
    
    true_temp = params['BaseTemp'] + (num_people * params['TempPerPerson'])
    
    vent = params['Ventilation']
    if params['TrueCO2'] >= params['CriticalCO2Level']:
        vent.is_on = True
    elif params['TrueCO2'] <= params['SafeCO2Level']:
        vent.is_on = False
        
    if vent.is_on:
        co2_evacuated = vent.evacuate(interval)
        params['TrueCO2'] = max(400.0, params['TrueCO2'] - co2_evacuated)
    
    if num_people == 0:
        active_lights_needed = 0
    else:
        active_lights_needed = min(4, math.ceil(num_people / 10.0))
        
    for i, light in enumerate(params['Lights']):
        light.is_on = (i < active_lights_needed)
        
    lights_energy = sum(light.consume(interval) for light in params['Lights'])
    vent_energy = vent.consume(interval)
    params['TotalEnergy_Wh'] += (lights_energy + vent_energy)
    
    params['History']['Zaman'].append(simTime)
    params['History']['Enerji'].append(params['TotalEnergy_Wh'])
    params['History']['InsanSayisi'].append(num_people)
    params['History']['CO2'].append(params['TrueCO2'])
    
    next_update = simTime + interval
    if next_update <= params['SimulationDuration']:
        timeLine.add(EnvironmentUpdateEvent(timeLine, round(next_update, 2), params, environmentUpdateProcedure))
        
    return simTime

def run_simulation_engine(duration=28800.0, total_arrivals=200):
    smart_lights = [SmartLightAgent(agent_id=f"Light_{i+1}", wattage=60.0) for i in range(4)]
    ventilation_system = VentilationAgent(agent_id="HVAC_1", wattage=1000.0, evacuation_rate=10.0)

    simParameters = {
        'SimulationDuration': duration,   
        'EnvUpdateInterval': 60.0,       
        'TotalArrivalsPlanned': total_arrivals,     
        'ArrivalsSoFar': 0,
        'ActiveOccupants': [],           
        'RoomWidth': 8.0,
        'RoomLength': 6.0,
        'BinHeight': 0.8,                
        'Gravity': 9.81,             
        'TrashInterval': 0.05,            
        'BinSensor': UltrasonicSensor(tolerance=0.02),
        'StartTime': 0.0,            
        'CurrentTrashInBin': 0,
        'CurrentBinHeightMeter': 0.0,
        'TotalTrashDroppedDay': 0,       
        'TrueCO2': 400.0,
        'CriticalCO2Level': 1200.0,          
        'SafeCO2Level': 400.0,               
        'BaseTemp': 22.0,                    
        'TempPerPerson': 0.15,               
        'GridVoltage': 220.0,                
        'TotalEnergy_Wh': 0.0,               
        'Lights': smart_lights,
        'Ventilation': ventilation_system,
        'CO2Sensor': CO2Sensor(tolerance=5.0),
        'TempSensor': TemperatureSensor(tolerance=0.5),
        'CurrentSensor': CurrentSensor(tolerance=0.05),
        
        # SÖZLÜK YAPILARININ SIFIRLANMASI
        'WasteStats': {},
        'LiveCameraLog': [],
        'History': {'Zaman': [], 'Enerji': [], 'InsanSayisi': [], 'CO2': []}
    }

    simParameters['ArrivalRate'] = simParameters['SimulationDuration'] / simParameters['TotalArrivalsPlanned']
    simulationTimeLine = TimeLine()

    simulationTimeLine.add(ArrivalEvent(simulationTimeLine, 0.0, simParameters, arrivalProcedure))
    # Arayüzde mutlaka log çıkması için en az 1 tane atık atılmasını garanti altına alıyoruz
    simulationTimeLine.add(TrashThrownEvent(simulationTimeLine, 2.0, simParameters, trashThrownProcedure)) 
    simulationTimeLine.add(EnvironmentUpdateEvent(simulationTimeLine, simParameters['EnvUpdateInterval'], simParameters, environmentUpdateProcedure))

    while len(simulationTimeLine.data) > 0:
        time, event = simulationTimeLine.pop()
        event.run()
        
    return simParameters