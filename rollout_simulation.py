
from system import Passenger
from itertools import combinations, product
from system import DecisionState
from system  import DRAPRT_MDP
from instance import stations,vehicles_data, passengers, capacity,travel_time_matrix
from copy import deepcopy
import random
import copy
import csv
import numpy as np
import queue
import itertools
import pandas as pd

class BasicRepositionStrategy:
    def __init__(self, stations, travel_time_matrix, capacity):
        self.stations = {station: data for station, data in stations.items() if data is not None}
        self.travel_time_matrix = travel_time_matrix
        self.capacity = capacity

    def reposition_actions(self, matched_state, vehicles_data):
        self.vehicles_data = vehicles_data
        reposition_actions = {}
        current_state = matched_state
        repositioned_vehicle_arrival_times = {}
        next_time = matched_state.current_time
        #print("next_time", next_time)
        passenger_count2 = {}

        max_stations = []

        min_stations = []

        matched_state.passenger_counts
        #print("matched_state.passenger_counts", matched_state.passenger_counts)
        for station_id, passenger_list in matched_state.passenger_counts.items():

            passenger_count2[station_id] = len(passenger_list)
        #print("passenger_count", passenger_count2)

        # Finde leere Stationen (außer "n0")
        for station_id, vehicle_count in matched_state.vehicle_counts.items():
            passenger_list = matched_state.passenger_counts.get(station_id, [])
            passenger_count = len(passenger_list)
            #balanced = (vehicle_count / passenger_count)
            #print(f"Passagieranzahl an Station {station_id}: {passenger_count}")
            #print(f"Fahrzeuganzahl an Station {station_id}: {vehicle_count}")

            balanced = (vehicle_count - passenger_count)
            if balanced < 0 :
                min_stations.append(station_id)
            if balanced > 1 :
                max_stations.append(station_id)
        #print("min_station", min_stations)
        #print("max_station", max_stations)

        max_vehicles = []
        for vehicle_id, max_stations in matched_state.vehicle_position.items():
            vehicle_data  = self.vehicles_data[vehicle_id]
            if vehicle_data.arrival_time is None or vehicle_data.arrival_time <= matched_state.current_time:
                max_vehicles.append(vehicle_id)
        #print("max_vehicles", max_vehicles)


        # print("empty_vehicles", empty_vehicles)
        if not max_vehicles and max_stations:
            return {}

        # Berechne die Reisezeit für jedes leere Fahrzeug zur neuen Passagierstation
        travel_times = {}
        if max_vehicles and min_stations:

            selected_vehicles2 = []
            selected_stations = []

            travel_times_proactive = {}
            for vehicle_id in max_vehicles:
                for station_id in min_stations:
                    # Berechne die Reisezeit zwischen dem leeren Fahrzeug und der leeren Station
                    travel_time = self.travel_time_matrix[matched_state.vehicle_position[vehicle_id]][station_id]
                    # Speichere die Reisezeit im Dictionary unter Verwendung einer Kombination von Fahrzeug-ID und Stations-ID
                    travel_times_proactive[(vehicle_id, station_id)] = travel_time
                    # print(f"travel_time(proaktive) {vehicle_id} -> {station_id}: {travel_time}")

                # Sortiere die Reisezeiten nach der Reisezeit und der Stationsnummer
            sorted_travel_times = sorted(travel_times_proactive.items(), key=lambda x: x[1])

            # print("sorted_travel_times:", sorted_travel_times)

            for (vehicle_id, selected_station), travel_time in sorted_travel_times:
                # Überprüfe, ob das Fahrzeug und die Station bereits ausgewählt wurden
                if vehicle_id not in selected_vehicles2 and selected_station not in selected_stations:
                    # Platziere das ausgewählte Fahrzeug an der ausgewählten Station
                    reposition_actions[vehicle_id] = selected_station
                    selected_vehicles2.append(vehicle_id)
                    selected_stations.append(selected_station)

                # Entferne die ausgewählten Fahrzeuge und Stationen aus den Listen der leeren Fahrzeuge und Stationen
            #empty_vehicles = [vehicle_id for vehicle_id in empty_vehicles if vehicle_id not in selected_vehicles2]
            #empty_station = [station_id for station_id in empty_stations if station_id not in selected_stations]

        # Führe die Verlegungsaktionen aus
        for vehicle_id in reposition_actions:
            new_destination = reposition_actions[vehicle_id]
            travel_time = self.travel_time_matrix[matched_state.vehicle_position[vehicle_id]][new_destination]
            # print(f"traveltime {vehicle_id}:", travel_time)
            arrival_time = next_time + travel_time  # Update arrival time based on travel time
            repositioned_vehicle_arrival_times[vehicle_id] = arrival_time
            # print(f"repositioned_vehicle_arrival_times{vehicle_id}", arrival_time)

            #  update vehicle's arrival time
            vehicle_data = self.vehicles_data[vehicle_id]
            vehicle_data.arrival_time = arrival_time
            vehicle_data.travel_time = travel_time

        for vehicle_id, new_destination in reposition_actions.items():
            current_state.vehicle_position[vehicle_id] = new_destination

        # print("------------------------------------------------------------------------------------------------")
        #print("Zeitpunkt:", next_time)
        #print("proactive_actions", reposition_actions )
        return reposition_actions

class EventSimulator:
    def __init__(self, lambda_rate_per_hour,max_time):
        self.lambda_rate = lambda_rate_per_hour / 60
        #self.lambda_rate_during_peak = lambda_rate_per_hour_during_peak / 60  # Umrechnung für Spitzenzeiten
        #self.lambda_rate_early_morning = lambda_rate_per_hour_early_morning / 60
        self.max_time = max_time
        self.event_list = queue.PriorityQueue()
        self.stations = [station for station in stations if station != "n0"]
        self.event_id_generator = itertools.count()

    def get_poisson_rate_for_time(self, current_time):

            return self.lambda_rate

    def generate_poisson_events(self, start_time):
        current_time = start_time
        #print("start_time(poisson):",start_time)
        local_event_list = queue.PriorityQueue()
        while current_time < self.max_time:
            poisson_rate = self.get_poisson_rate_for_time(current_time)
            for station in self.stations:
                event_count = np.random.poisson(poisson_rate)

                for _ in range(event_count):
                    station = random.choice(self.stations)
                    possible_destinations = [s for s in self.stations if s != station]
                    destination_station = random.choice(possible_destinations)

                    event_id = next(self.event_id_generator)
                    event = {"arrival_time": current_time, "station": station, "destination": destination_station}
                    local_event_list.put((event['arrival_time'], event_id, event))

            current_time += 1

        return local_event_list

class RolloutSimulation:

    def __init__(self, passengers,travel_time_matrix):
        self.passengers = passengers
        self.travel_time_matrix = travel_time_matrix
        self.stations = stations

    def create_new_passenger(self, passenger_id, station_id, destination_station, arrival_time):
        passenger = Passenger(passenger_id, station_id, destination_station, arrival_time )
        self.passengers[passenger_id] = passenger

        if station_id not in self.station_queues:
            self.station_queues[station_id] = []
        self.station_queues[station_id].append(passenger_id)

        return passenger

    def find_available_vehicle_at_station(self, new_passenger_station , state, vehicles_data):
        self.vehicles_data = vehicles_data

        available_vehicles = []

        for vehicle_id, dest_station in state.vehicle_position.items():
            #print("Checking vehicle_id:", vehicle_id)
            #print("Current destination:", dest_station)
            if dest_station == new_passenger_station :
                #print("dest_station == new_passenger_station:",dest_station,new_passenger_station )
                vehicle_data = self.vehicles_data[vehicle_id]
                # Überprüfe, ob das Fahrzeug bereits am Zielort ist oder rechtzeitig ankommen kann
                if vehicle_data.arrival_time is None or vehicle_data.arrival_time <= state.current_time:
                    #print("vehicle_data.arrival_time(find):", vehicle_data.arrival_time)
                    #print("state.current_time(find):", state.current_time)
                    available_vehicles.append(vehicle_id)
        #print("available_vehicles:", available_vehicles)
        return available_vehicles

    def match_passengers_to_vehicles( self, state, vehicles_data):
        self.vehicles_data = deepcopy(vehicles_data)

        updated_state = deepcopy(state)
        #updated_state.current_time = state.current_time +1
        unassigned_passengers = []
        repositioned_vehicle_arrival_times = {}
        #print("Rollout_matching_time:", updated_state.current_time)
        for station_id, passengers in updated_state.passenger_counts.items():
            #print("Passagieranzahlen(match):", updated_state.passenger_counts)
            # Überprüfe, ob die Station im Dictionary self.stations vorhanden ist
            if station_id in self.stations:
                sorted_passengers = sorted(passengers)
                for passenger_id in sorted_passengers:
                    passenger = self.passengers[passenger_id]
                    #print("Warte_passenger:", sorted_passengers)
                    available_vehicles = self.find_available_vehicle_at_station(station_id, updated_state,vehicles_data)
                    available_vehicles = [v for v in available_vehicles if
                                          len(self.vehicles_data[v].passenger_ids) == 0]
                    #print("available_vehicles(match)", available_vehicles)
                    if available_vehicles:
                        vehicle_id = available_vehicles[0]

                        if len(self.stations) > 0:
                            random_destination = random.choice(list(self.stations.keys()))
                        else:
                            random_destination = None

                        if random_destination:
                            travel_time = self.travel_time_matrix[station_id][random_destination]

                            # Aktualisieren  die Ankunftszeit des Fahrzeugs
                            vehicle_data = self.vehicles_data[vehicle_id]
                            vehicle_data.destination_station = random_destination
                            vehicle_data.travel_time = travel_time
                            vehicle_data.arrival_time = updated_state.current_time + travel_time
                            #vehicle_data.rest_time = vehicle_data.arrival_time - updated_state.current_time
                            #print("state.current_time ,travel_time",updated_state.current_time, travel_time )
                            #print("vehicle_data.arrival_time", vehicle_data.arrival_time)

                            self.assign_passenger_to_vehicle(passenger, vehicle_id, updated_state, updated_state.current_time)

                            # Speichern die aktualisierte Ankunftszeit für das repositionierte Fahrzeug
                            repositioned_vehicle_arrival_times[vehicle_id] = vehicle_data.arrival_time

                            # print("Match:", state.current_time)
                            # print("random_destination", random_destination)
                            # print(f"vehicle_data.arrival_time{vehicle_id}:", vehicle_data.arrival_time)

                            #print(f"Passagier {passenger_id} wurde dem repositionierten Fahrzeug {vehicle_id} zugewiesen.{updated_state.current_time}")


                            available_vehicles.remove(vehicle_id)
                        else:
                            continue

                    else:
                        unassigned_passengers.append(passenger_id)
                        # print("unassign:",unassigned_passengers)

                # Entferne zugewiesene Passagiere von der Station

                updated_state.passenger_counts[station_id] = [
                    passenger_id for passenger_id in updated_state.passenger_counts[station_id]
                    if passenger_id in unassigned_passengers
                ]
            else:
                # Station ist nicht im Dictionary self.stations vorhanden
                print(f"Warnung: Station {station_id} nicht im Stationsdictionary gefunden.")

        #print("Passagieranzahlen(match2):", updated_state.passenger_counts)
        return updated_state

    def assign_passenger_to_vehicle(self, passenger, vehicle_id, state, assignment_time):
        vehicle_data = self.vehicles_data[vehicle_id]
        passenger.wait_time = max(0, state.current_time - passenger.arrival_time)
        passenger.vehicle_assigned = True
        passenger.assignment_time = assignment_time
        passenger.calculate_wait_time(assignment_time)


class SimulationManager_roll:
    def __init__(self, mdp, passengers, reposition_strategy, vehicles_data,travel_time_matrix):
        self.mdp = mdp
        self.reposition_strategy = reposition_strategy
        self.passengers = passengers
        self.station_queues = {}
        self.stations = stations
        self.max_steps = None
        self.state = None
        self.history = []
        self.reposition_actions = {}
        self.new_passenger = None
        self.new_passenger_station  = None
        self.vehicles_data = vehicles_data
        self.travel_time_matrix = travel_time_matrix
        self.vehicle_travel_times = {}
        self.updated_vehicle_positions = {}
        self.reposition_actions_history = {}
        self.actions_with_rewards = {}
        self.decision_states = []
        self.event_list = queue.PriorityQueue()
        #self.rollout = rollout
        self.event_simulator = event_simulator
        self.passenger_wait_time = []
        self.passenger_destinations = {}

    def create_new_passenger(self, passenger_id, station_id, destination_station, arrival_time):
        passenger = Passenger(passenger_id, station_id, destination_station, arrival_time, )
        self.passengers[passenger_id] = passenger

        if station_id not in self.station_queues:
            self.station_queues[station_id] = []
        self.station_queues[station_id].append(passenger_id)

        return passenger

    def calculate_total_waiting_time(self, state):
        total_waiting_time = 0
        for station_id, passengers in state.passenger_counts.items():
            for passenger_id in passengers:
                passenger = self.passengers[passenger_id]
                if passenger_id.startswith('passenger'):
                    total_waiting_time += passenger.wait_time
                else:
                    vehicle_id = self.mdp.find_available_vehicle_at_station(station_id, state)
                    if vehicle_id:
                        waiting_time = self.mdp.calculate_waiting_time(passenger_id, vehicle_id)
                        total_waiting_time += waiting_time
        return total_waiting_time


    def calculate_total_waiting_time_list(self, state):
        total_waiting_time = 0
        for station_id, passengers in state.passenger_list .items():
            for passenger_id in passengers:
                passenger = self.passengers[passenger_id]
                if passenger_id.startswith('passenger'):
                    total_waiting_time += passenger.wait_time
                else:
                    vehicle_id = self.mdp.find_available_vehicle_at_station(station_id, state)
                    if vehicle_id:
                        waiting_time = self.mdp.calculate_waiting_time(passenger_id, vehicle_id)
                        total_waiting_time += waiting_time
        return total_waiting_time


    def calculate_average_waiting_time_per_station(self, state):
        average_waiting_times = {}
        for station_id, passengers in state.passenger_counts.items():
            total_waiting_time = 0
            total_passengers = 0

            for passenger_id in passengers:
                passenger = self.passengers[passenger_id]
                total_waiting_time += passenger.wait_time
                total_passengers += 1

            if total_passengers > 0:
                average_waiting_times[station_id] = total_waiting_time / total_passengers
            else:
                average_waiting_times[
                    station_id] = 0  # Setzen Sie die Wartezeit auf 0, wenn keine Passagiere an dieser Station warten

            #print("total_passengers at Station", station_id, ":", total_passengers)

        return average_waiting_times

    def find_available_vehicle_at_station(self, new_passenger_station , state,vehicles_data):
        self.vehicles_data = vehicles_data
        #print( "------------------------------find_available_vehicle_at_statio---------------------------------------------------------")
        #print("find", state.current_time)
        #for vehicle_id, vehicle_obj in self.vehicles_data.items():
            #print(f"find{vehicle_id}: {vehicle_obj}")

        available_vehicles = []

        for vehicle_id, dest_station in state.vehicle_position.items():
            #print("Checking vehicle_id:", vehicle_id)
            #print("Current destination:", dest_station)
            if dest_station == new_passenger_station :
                #print("dest_station == new_passenger_station:",dest_station,new_passenger_station )
                vehicle_data = self.vehicles_data[vehicle_id]
                # Überprüfe, ob das Fahrzeug bereits am Zielort ist oder rechtzeitig ankommen kann
                if vehicle_data.arrival_time is None or vehicle_data.arrival_time <= state.current_time:
                    #print("vehicle_data.arrival_time(find):", vehicle_data.arrival_time)
                    #print("state.current_time(find):", state.current_time)
                    available_vehicles.append(vehicle_id)
        #print("available_vehicles:", available_vehicles)
        return available_vehicles

    def match_passengers_to_vehicles(self, state,vehicles_data):
        self.vehicles_data = deepcopy(vehicles_data)
        #print("------------------------------matching_time---------------------------------------------------------")
       # print("matching_time", state.current_time)
        #for vehicle_id, vehicle_obj in self.vehicles_data.items():
            #print(f"matching{vehicle_id}: {vehicle_obj}")

        updated_state = deepcopy(state)
        unassigned_passengers = []
        repositioned_vehicle_arrival_times = {}
        passenger_travel_times = {}
        assigned_passenger_count = 0
        updated_state.passenger_travel_times = passenger_travel_times
        match_action = {}
        for station_id, passengers in updated_state.passenger_counts.items():
            if station_id in self.stations:
                for passenger_id in passengers:
                    passenger_objects = [self.passengers[passenger_id] for passenger_id in passengers]
                    sorted_passengers = sorted(passenger_objects, key=lambda passenger: passenger.get_wait_time(),
                                               reverse=True)
                    # print("sorted_passengers ", sorted_passengers )
                    for passenger_obj in sorted_passengers:
                        passenger_id = passenger_obj.passenger_id
                        passenger = self.passengers[passenger_id]
                        passenger_destination = passenger.destination_station
                        available_vehicles = simulation_manager.find_available_vehicle_at_station(station_id, updated_state,self.vehicles_data)
                        #print("available_vehicles(match)", available_vehicles)
                        if available_vehicles:
                            vehicle_id = available_vehicles[0]

                            #passenger_destination = self.passenger_destinations.get(passenger_id)

                            # print("passenger_destination:",passenger_destination)

                            if passenger_destination:
                                travel_time = self.travel_time_matrix[station_id][passenger_destination]
                                vehicle_data = self.vehicles_data[vehicle_id]
                                vehicle_data.destination_station = passenger_destination
                                vehicle_data.travel_time = travel_time
                                vehicle_data.arrival_time = updated_state.current_time + travel_time
                                passenger_travel_times[vehicle_id] = travel_time
                                assigned_passenger_count += 1

                                # print("state.current_time ,travel_time", updated_state.current_time, travel_time)
                                # print("vehicle_data.arrival_time", vehicle_data.arrival_time)

                                self.assign_passenger_to_vehicle(passenger, vehicle_id, updated_state,
                                                                 state.current_time)

                                # Speichern  die aktualisierte Ankunftszeit für das umpositionierte Fahrzeug
                                repositioned_vehicle_arrival_times[vehicle_id] = vehicle_data.arrival_time

                                updated_state.vehicle_position[vehicle_id] = passenger_destination


                            # print("random_destination", random_destination)
                            # print(f"vehicle_data.arrival_time{vehicle_id}:", vehicle_data.arrival_time)
                            # print("Match:", state.current_time)
                            #print( f"Passagier {passenger_id} wurde dem repositionierten Fahrzeug {vehicle_id} zugewiesen.{updated_state.current_time}")
                            available_vehicles.remove(vehicle_id)

                        else:
                            unassigned_passengers.append(passenger_id)
                            # print("unassigned_passengers ", unassigned_passengers)

                    # Entferne zugewiesene Passagiere von der Station

                    updated_state.passenger_counts[station_id] = [
                        passenger_id for passenger_id in updated_state.passenger_counts[station_id]
                        if passenger_id in unassigned_passengers
                    ]

        return updated_state, assigned_passenger_count

    def assign_passenger_to_vehicle(self, passenger, vehicle_id, state, assignment_time):
        vehicle_data = self.mdp.vehicles_data[vehicle_id]
        passenger.wait_time = max(0, state.current_time - passenger.arrival_time)
        passenger.vehicle_assigned = True
        passenger.assignment_time = assignment_time
        vehicle_data.passenger_ids.append(passenger.passenger_id)
        # state.passenger_counts[vehicle_data.destination_station].append(passenger.passenger_id)
    #passenger.calculate_wait_time(assignment_time)
    #vehicle_data.passenger_ids.append(passenger.passenger_id)
    # state.passenger_counts[vehicle_data.destination_station].append(passenger.passenger_id)

    def calculate_reward(self, total_waiting_time, total_travel_time, alpha):
        reward = total_waiting_time + alpha * total_travel_time
        return reward




    def action_state(self, matched_state, action, new_passengers,vehicles_data):
        self.vehicles_data = deepcopy(vehicles_data)

        state = deepcopy(matched_state)

        reposition_actions = action
        #print("Zeitpunkt:", state.current_time)

        passenger_stations = []
        new_passenger_id = None
        new_passenger_station = None

        for passenger_id, start_station, destination_station , arrival_time in new_passengers:
            passenger_stations.append(start_station)
            new_passenger_station = start_station
            new_passenger_id = passenger_id

        if new_passenger_station and destination_station :
            # state.passenger_counts[new_passenger_station].append(new_passenger_id)
            self.passenger_destinations[passenger_id] = destination_station
            # print(f"{new_passenger_id}", passenger_destination)
            # print("state.passenger_counts", state.passenger_counts)

        for station_id, passengers in state.passenger_counts.items():
            passenger_wait_time = {}
            #print("--------------------------run_simulation--------------------------------------")
            #print("new:Zeit:",state.current_time)
            #print(f"Passenger_list", state.passenger_counts, next_time)
            for passenger_id in passengers:
                passenger = self.passengers[passenger_id]
                #print(f"Überprüfung des Passagiers {passenger_id}: Ankunftszeit = {passenger.arrival_time}, Aktuelle Zeit = {state.current_time}")
                passenger.calculate_wait_time(state.current_time)
                individual_waiting_time = passenger.get_wait_time()
                self.passenger_wait_time.append((passenger_id, individual_waiting_time))
                #print(f"Wartezeit von Passagier {passenger_id} : {individual_waiting_time} Minuten")


        vehicle_stations = {}  # Ein Dictionary, um die Werte für jedes Fahrzeug zu speichern

        for vehicle_id, station in state.vehicle_position.items():
            vehicle_stations[vehicle_id] = station
            # print(f"{vehicle_id}: {station}")

        # Schritt 2: Bestimmen der Repositionierungsaktionen basierend auf dem aktuellen Zustand

        """
        reposition_actions = {}
        if new_passenger_station is not None:
            reposition_actions = self.reposition_strategy.reposition_actions(state, vehicles_data)

        if reposition_actions is None:
            reposition_actions = {}

        """
        # Schritt 3: Aktualisieren der Fahrzeugpositionen basierend auf den Repositionsaktionen
        updated_vehicle_positions = dict(state.vehicle_position)
        updated_vehicle_travel_times = {}  # Ein neues Dictionary für die aktualisierten Reisezeiten
        total_travel_time = 0
        reposition_times = {}

        for vehicle_id, new_station_id in reposition_actions.items():
            updated_vehicle_positions[vehicle_id] = new_station_id

            # Berechne die aktualisierte Reisezeit und aktualisiere sie
            travel_time = self.travel_time_matrix[vehicle_stations[vehicle_id]][new_station_id]
            reposition_times[vehicle_id] = travel_time

            # Aktualisiere  die Fahrzeugdaten, wenn nötig
            vehicle_data = self.vehicles_data[vehicle_id]
            vehicle_data.destination_station = new_station_id
            vehicle_data.arrival_time = state.current_time + travel_time
            vehicle_data.travel_time = travel_time
            total_travel_time += travel_time

        #for vehicle_id, vehicle_obj in self.vehicles_data.items():
            #print("-----------------------------------Reposition------------------------------------------------------")
            #print(f"{vehicle_id}: {vehicle_obj}")

            # Addiere die Reisezeit zum Gesamtwert
            # print(f"Repositionierungs_zeit{vehicle_id}:", travel_time)
            # Debugging-Statement: Überprüfe die Aktualisierung von reposition_times
            # print(f"Fahrzeug {vehicle_id}: Repositionierungszeit = {travel_time} Minuten")

        # print("Gesamte Traveltime der Fahrzeuge:", total_travel_time)

        # Schritt 4: Erstellen eines aktualisierten Zustands (Kopie des aktuellen Zustands)
        updated_state = deepcopy(state)

        # Schritt 6: Aktualisieren der Anzahl der verfügbaren Fahrzeuge an den Stationen

        updated_vehicle_counts = {
            station_id: len([
                vehicle_id
                for vehicle_id, dest_station in updated_vehicle_positions.items()
                if dest_station == station_id
            ])
            for station_id in state.passenger_counts.keys()
        }

        # Schritt 8: Erstellen des neuen Zustands

        new_state = DecisionState(state.current_time, updated_vehicle_positions, updated_state.passenger_counts,
                                  updated_vehicle_counts)

        new_state.reposition_times = reposition_times

        new_state.reposition_actions = reposition_actions

        new_state.passenger_list = state.passenger_counts

        return new_state

    def read_and_add_new_passengers(self, state, next_time):
        self.state.current_time = next_time
        new_passengers = []

        initial_state = deepcopy(state)

        with open("passenger_data1.csv", 'r', newline='') as csvfile:
            csv_reader = csv.reader(csvfile)
            for passenger_id, start_station, destination_station, arrival_time in csv_reader:
                if int(arrival_time) == next_time:
                    new_passengers.append((passenger_id, start_station, destination_station, arrival_time))

        for passenger_id, start_station, destination_station , arrival_time in new_passengers:
            new_passenger = self.create_new_passenger(passenger_id, start_station, destination_station,int(arrival_time))
            new_passenger.calculate_wait_time(next_time)
            initial_state.passenger_counts[start_station].append(passenger_id)


        return  initial_state, new_passengers


    def rollout_next_state(self,state, event, vehicles_data):
        self.vehicles_data = deepcopy(vehicles_data)
        #for vehicle_id, vehicle_obj in self.vehicles_data.items():
           #print(f"rollout_next_state{vehicle_id}: {vehicle_obj}")

        new_passenger_station = event["station"]
        new_passenger_destination = event["destination"]  # Zielstation des Passagiers
        current_time = event['arrival_time']
        #print("current_time", current_time)

        # Erstelle den neuen Passagier mit Start- und Zielstation
        new_passenger_id = f"(roll)passenger_{event['arrival_time']}"
        new_passenger = self.create_new_passenger(new_passenger_id, new_passenger_station,new_passenger_destination, current_time)

        #new_passenger = rollout.passengers[new_passenger_id]
        new_passenger.calculate_wait_time(state.current_time)
        #print("state.current_time",state.current_time)

        if new_passenger_station and new_passenger:
            state.passenger_counts[new_passenger_station].append(new_passenger_id)


        vehicle_stations = {}  # Ein Dictionary, um die Werte für jedes Fahrzeug zu speichern

        for vehicle_id, station in state.vehicle_position.items():
            vehicle_stations[vehicle_id] = station
        # print(f"{vehicle_id}: {station}")

        # Schritt 2: Bestimmen der Repositionierungsaktionen basierend auf dem aktuellen Zustand
        reposition_actions = {}
        if new_passenger_station is not None:
            reposition_actions = self.reposition_strategy.reposition_actions(state, vehicles_data)
            # print("------------------------------------------------------------------------------------------------")
            # print("Zeitpunkt:", next_time)
            # print("reposition_actions(event):", reposition_actions)

        # Schritt 3: Aktualisieren der Fahrzeugpositionen basierend auf den Repositionsaktionen
        updated_vehicle_positions = dict(state.vehicle_position)
        updated_vehicle_travel_times = {}  # Ein neues Dictionary für die aktualisierten Reisezeiten
        total_travel_time = 0
        reposition_times = {}

        for vehicle_id, new_station_id in reposition_actions.items():
            updated_vehicle_positions[vehicle_id] = new_station_id

            # Berechne die aktualisierte Reisezeit
            travel_time = self.travel_time_matrix[vehicle_stations[vehicle_id]][new_station_id]
            reposition_times[vehicle_id] = travel_time

            # Aktualisiere auch die Fahrzeugdaten, wenn nötig
            vehicle_data = self.vehicles_data[vehicle_id]
            vehicle_data.arrival_time = current_time + travel_time
            vehicle_data.travel_time = travel_time
            total_travel_time += travel_time  # Addiere die Reisezeit zum Gesamtwert
            # print(f"Repositionierungs_zeit{vehicle_id}:", travel_time)
            # Debugging-Statement: Überprüfe die Aktualisierung von reposition_times
            # print(f"Fahrzeug {vehicle_id}: Repositionierungszeit = {travel_time} Minuten")

        # print("Gesamte Traveltime der Fahrzeuge:", total_travel_time)

        # Schritt 4: Erstellen eines aktualisierten Zustands (Kopie des aktuellen Zustands)
        updated_state = deepcopy(state)

        # Schritt 5: Aktualisieren der Wartezeiten basierend auf dem gematchten Zustand
        for station_id, passengers in state.passenger_counts.items():
            # print("updated_state.passenger_counts(sim)", matched_state.passenger_counts)
            for passenger_id in passengers:
                passenger = self.passengers[passenger_id]
                passenger.calculate_wait_time(current_time)
                individual_waiting_time = passenger.get_wait_time()
                # print("Zeitpunkt:", next_time)
                # print(  f"Wartezeit von Passagier {passenger_id} an Station {station_id}: {individual_waiting_time} Minuten")

        # Schritt 6: Aktualisieren der Anzahl der verfügbaren Fahrzeuge an den Stationen
        updated_vehicle_counts = {
            station_id: len([
                vehicle_id
                for vehicle_id, dest_station in updated_state.vehicle_position.items()
                if dest_station == station_id
            ])
            for station_id in updated_state.passenger_counts.keys()
        }

        # Schritt 8: Erstellen des neuen Zustands
        rollout_new_state = DecisionState(current_time , updated_vehicle_positions, updated_state.passenger_counts,
                                  updated_vehicle_counts)

        rollout_new_state.reposition_times = reposition_times

        rollout_new_state.reposition_actions = reposition_actions

        return rollout_new_state

    def rollout_simulation(self):
        total_assigned_passengers = 0
        self.decision_states = []
        self.best_actions_history = {}
        self.state = self.mdp.get_initial_state()
        self.initial_data = []
        self.passenger_waiting_times = {}
        self.total_waiting_times = []
        self.match_history = []

        for step in range(self.max_steps):
            if self.state.current_time > max_steps:
                break

            next_time = self.state.current_time + 1

            initial_state,new_passengers = self.read_and_add_new_passengers(self.state, next_time)
            if new_passengers:
                self.initial_data.append(initial_state)

            for station_id, passengers in initial_state.passenger_counts.items():
                for passenger_id in passengers:
                    passenger = self.passengers[passenger_id]
                    # print(f"Überprüfung des Passagiers {passenger_id}: Ankunftszeit = {passenger.arrival_time}, Aktuelle Zeit = {state.current_time}")
                    passenger.calculate_wait_time(initial_state.current_time)
                    individual_waiting_time = passenger.get_wait_time()
                    self.passenger_wait_time.append((passenger_id, individual_waiting_time))
                    #print(f"Wartezeit von Passagier {passenger_id} : {individual_waiting_time} Minuten")

                    if passenger_id not in self.passenger_waiting_times:
                        self.passenger_waiting_times[passenger_id] = []
                    self.passenger_waiting_times[passenger_id].append(individual_waiting_time)

            matched_state, assigned_passenger_count = simulation_manager.match_passengers_to_vehicles(initial_state,self.vehicles_data)

            self.match_history.append(matched_state)

            total_assigned_passengers += assigned_passenger_count

            #print("---------------------------matched_state-------------------------------------")
            #print(f"Zeitpunkt {matched_state.current_time}:")
            #print("Fahrzeugpositionen:", matched_state.vehicle_position)
            #print("Passagieranzahlen:", matched_state.passenger_counts)
            #print(f"Anzahl der Fahrzeuge an den Stationen:", matched_state.vehicle_counts)
            #print(f"machting:", assigned_passenger_count)

            original_vehicles_data = copy.deepcopy(self.vehicles_data)
            best_action = None
            best_reward = float('inf')

            if new_passengers:


                passenger_count2 = {}
                max_stations = []
                min_stations = []
                for station_id, passenger_list in matched_state.passenger_counts.items():
                    passenger_count2[station_id] = len(passenger_list)

                for station_id, vehicle_count in matched_state.vehicle_counts.items():
                    passenger_list = matched_state.passenger_counts.get(station_id, [])
                    passenger_count = len(passenger_list)

                    balanced = (vehicle_count - passenger_count)
                    if balanced < 0:
                        min_stations.append(station_id)
                    if balanced > 1:
                        max_stations.append(station_id)
                #print("min_station", min_stations)
                #print("max_station", max_stations)

                max_vehicles = []
                for vehicle_id, max_stations in self.state.vehicle_position.items():
                    vehicle_data = self.vehicles_data[vehicle_id]
                    if vehicle_data.arrival_time is None or vehicle_data.arrival_time <= self.state.current_time:
                        max_vehicles.append(vehicle_id)
                #print("max_vehicles:", max_vehicles)

                possible_actions = []

                #  alle Möglichkeiten der Anzahl der Fahrzeuge, die bewegt werden sollen (1 bis alle)
                for r in range(1, len(max_vehicles) + 1):
                    # Erstelle Kombinationen der Fahrzeuge
                    for vehicles_subset in combinations(max_vehicles, r):
                        for stations_subset in product(min_stations, repeat=r):
                            # Erzeuge die Aktionen, die Fahrzeuge den Stationen zuordnen
                            action = dict(zip(vehicles_subset, stations_subset))
                            possible_actions.append(action)
                #print("all_possible_combinations", possible_actions)
                if not possible_actions:
                    possible_actions = [{}]

                decision_time = matched_state.current_time +1
                future_events_queue = event_simulator.generate_poisson_events(decision_time)
                all_future_events = list(future_events_queue.queue)


                for action in possible_actions:
                    updated_vehicles_data = deepcopy(original_vehicles_data)
                    new_state = self.action_state(matched_state, action, new_passengers,updated_vehicles_data)
                    events_queue_copy = queue.Queue()
                    for event_time, event_id, event in all_future_events:
                        events_queue_copy.put((event_time, event_id, event))

                    #print("---------------------------action_state-------------------------------------")
                    #print(f"Zeitpunkt {new_state.current_time}:")
                    #print("reposition_actions:", new_state.reposition_actions)
                    #print("Fahrzeugpositionen:", new_state.vehicle_position)
                    #print("Passagieranzahlen:", new_state.passenger_counts)
                    #print(f"Anzahl der Fahrzeuge an den Stationen:", new_state.vehicle_counts)

                    total_waiting_time = 0
                    for station_id, passengers in new_state.passenger_counts.items():
                        for passenger_id in passengers:
                            passenger = self.passengers[passenger_id]
                            passenger.calculate_wait_time(new_state.current_time)
                            individual_waiting_time = passenger.get_wait_time()
                            #print(f"Wartezeit von Passagier {passenger_id} an Station {station_id}: {individual_waiting_time} Minuten")

                    # Berechnen der Gesamtwartezeit und der Belohnungen
                    total_waiting_time += individual_waiting_time
                    # total_waiting_time = self.calculate_total_waiting_time(new_state)
                    #print("Gesamte Wartezeit der Kunden:", total_waiting_time)

                    total_travel_time = 0
                    total_reward = 0
                    reward = 0
                    for vehicle_id, reposition_time in new_state.reposition_times.items():
                        total_travel_time += reposition_time
                        reward = self.calculate_reward(total_waiting_time, total_travel_time, alpha=0.3)
                        # print(f"Belohnung nach Repositionierung:{vehicle_id}", reward)

                    total_reward += reward
                    #print("total_reward", total_reward)
                    #print( "------------------------------------------------------------------------------------------------")

                    rollout_vehicles_data = copy.deepcopy(self.vehicles_data)

                    rollout_state = copy.deepcopy(new_state)

                    #for vehicle_id, vehicle_obj in rollout_vehicles_data.items():
                        #print(f"ROLL(VOR){vehicle_id}: {vehicle_obj}")

                    expected_future_reward = simulation_manager.rollout_event(rollout_state,
                                                                               rollout_vehicles_data,
                                                                               decision_time,
                                                                               events_queue_copy)

                    total_value = reward + expected_future_reward

                    if total_value < best_reward:
                        best_reward = total_value
                        best_action = action


                self.best_actions_history[new_state.current_time] = best_action
                #print("best_reward", best_reward)

                new_vehicles_data = copy.deepcopy(original_vehicles_data)
                new_state_copy = deepcopy(matched_state)
                self.state = simulation_manager.action_state(new_state_copy, best_action,new_passengers,
                                                                     new_vehicles_data)

                self.vehicles_data = deepcopy(simulation_manager.vehicles_data)

                print( "------------------------------------------------------------------------------------------------")
                print("-----------------------------------Ergebnis (Aktualisierung)------------------------------------------------------")
                print("Zeitpunkt (new):", self.state.current_time)
                print("Repositionierungsaktionen:", self.state.reposition_actions)
                print("Fahrzeugpositionen:", self.state.vehicle_position)
                print("Passagieranzahl:", self.state.passenger_counts)

                self.decision_states.append(copy.deepcopy(self.state))


            else:

                self.state = matched_state

            passenger_max_waiting_time = {}
            for passenger_id, waiting_times in self.passenger_waiting_times.items():
                passenger_max_waiting_time[passenger_id] = max(waiting_times)

            for passenger_id, max_waiting_time in passenger_max_waiting_time.items():
                self.total_waiting_times.append((passenger_id, max_waiting_time))
                # print(f"Maximale Wartezeit von Passagier {passenger_id}: {max_waiting_time} Minuten")

        #print( "----------------------total_assigned_passengers------------------------------------------------------------")

        #print(f"Gesamtzahl der gematchten Passagiere über alle Schritte: {total_assigned_passengers}")


        return   self.decision_states, self.best_actions_history, self.total_waiting_times, self.match_history

            #if has_new_passengers:

    def rollout_event(self, initial_state, original_vehicles_data, decision_time, events_queue_copy):
        num_simulations = 2
        accumulated_rewards = 0
        self.roll_step = 60*20

        # Erstelle eine separate Queue, um die Ereignisse für die Rollout-Simulation zu speichern
        rollout_event_queue = queue.Queue()

        # Kopiere die Ereignisse aus events_queue_copy in die Rollout-Simulation-Queue
        for event_time, event_id, event in list(events_queue_copy.queue):
            rollout_event_queue.put((event_time, event_id, event))

        for simulation_index in range(num_simulations):
            #print( "------------------------------------------------------------------------------------------------")
            #print(f"--- Beginn der Simulation Roll {simulation_index + 1} ---")

            # Kopiert den Anfangszustand und die Fahrzeugdaten für diese Simulation
            self.rollout_state_initial = copy.deepcopy(initial_state)
            self.rollout_state_initial.current_time += 1
            match_vehicles_data = copy.deepcopy(original_vehicles_data)

            future_events_queue = event_simulator.generate_poisson_events(decision_time)
            all_future_events = list(future_events_queue.queue)

            total_rollouts_processed = 0
            for step in range(self.roll_step):
                if total_rollouts_processed >= 5:
                    break
                rollout_matching_time = self.rollout_state_initial.current_time
                #print("rollout_matching_time", rollout_matching_time)
                rollout_matched_state = rollout.match_passengers_to_vehicles(self.rollout_state_initial,
                                                                             match_vehicles_data)


                rollout_vehicles_data = copy.deepcopy(match_vehicles_data)

                # Verarbeiten der nächsten 5 Ereignisse, die zur aktuellen Zeit stattfinden
                events_processed = 0
                while not rollout_event_queue.empty()  and total_rollouts_processed < 5:
                    next_event_time, _, _ = rollout_event_queue.queue[0]  # Vorausschau ohne zu entfernen
                    #print(f"next_event time: {next_event_time}, rollout_matching: {rollout_matching_time}")
                    if next_event_time == rollout_matching_time:
                        event_time, event_id, event = rollout_event_queue.get()  # Event entfernen
                        #print(f"Verarbeiten von Event {event_id} zum Zeitpunkt {event_time}")
                        #print("---------------------------------rollout_state -------------------------------------")
                        # Aktualisier den Zustand basierend auf dem Ereignis
                        rollout_state = simulation_manager.rollout_next_state(rollout_matched_state, event,
                                                                              rollout_vehicles_data)
                        events_processed += 1

                        total_rollouts_processed += 1

                        if total_rollouts_processed > 5:
                            break

                        # Verwenden des aktualisierten Zustands für den nächsten Durchgang
                        #print("-------------------------------rollout----------------------------------------")
                        #print("rollout:", rollout_state.current_time)
                        #print("reposition_actions:", rollout_state.reposition_actions)
                        #print("Fahrzeugposition", rollout_state.vehicle_position)
                        #print("Fahrzeugposition", rollout_state.vehicle_counts)
                        #print("Passenger", rollout_state.passenger_counts)
                        #print(f"Total rollouts processed: {total_rollouts_processed}")

                        total_waiting_time = 0
                        for station_id, passengers in rollout_state.passenger_counts.items():
                            for passenger_id in passengers:
                                passenger = self.passengers[passenger_id]
                                passenger.calculate_wait_time(rollout_state.current_time)
                                individual_waiting_time = passenger.get_wait_time()
                                #print( f"Wartezeit von Passagier {passenger_id} an Station {station_id}: {individual_waiting_time} Minuten")

                        # Berechnen der Gesamtwartezeit und der Belohnungen
                        total_waiting_time += individual_waiting_time
                        # total_waiting_time = self.calculate_total_waiting_time(rollout_state)
                        #print("Gesamte Wartezeit der Kunden:", total_waiting_time)

                        total_travel_time = 0
                        total_reward = 0
                        for vehicle_id, reposition_time in rollout_state.reposition_times.items():
                            # print(f"Belohnung nach Repositionierung:{vehicle_id}", reward)
                            total_travel_time += reposition_time
                            #print("total_travel_time:", total_travel_time)

                        reward = self.calculate_reward(total_waiting_time, total_travel_time, alpha=0.3)
                        #print(f"Belohnung nach Repositionierung:", reward)

                        accumulated_rewards += reward

                        rollout_matched_state = rollout_state
                        match_vehicles_data = copy.deepcopy(rollout_vehicles_data)
                        self.rollout_state_initial.current_time += 1


                    else:
                        # Wenn das nächste Event nicht zur aktuellen Zeit stattfindet, beenden die Schleife
                        break


                #print("------------------------------------------------------------------------------------------------")

                self.rollout_state_initial = copy.deepcopy(rollout_matched_state)

                self.rollout_state_initial.current_time += 1
                # self.rollout_state_initial = rollout_matched_state
                # rollout_matched_state = deepcopy(rollout_matched_state)
        #print("total_rollouts_processed", total_rollouts_processed)

        expected_future_reward = accumulated_rewards/num_simulations
        #print("expected_future_reward:", expected_future_reward)

        return expected_future_reward


    def result_rollout(self):
        total_wait_time = 0
        count_passengers = 0
        total_travel_time_sum = 0
        total_reposition_actions_count = 0
        self.collected_data = []
        self.passenger_list = []
        self.peak_passenger_list = []
        self.passenger_travel_data = []

        for index, matched_state in enumerate(self.match_history):
            #print("----------------------Match---------------------------------------------------------------")
            #("Zeitpunkt:", matched_state.current_time)
            #print("passenger_travel_times", matched_state.passenger_travel_times)
            #print("Gesamte Passagier-Reisezeit:", sum(matched_state.passenger_travel_times.values()))

            if matched_state.passenger_travel_times:

                passenger_travel_time = {
                    "Zeitpunkt": matched_state.current_time,
                    "passenger_travel_times": sum(matched_state.passenger_travel_times.values())
                }
                self.passenger_travel_data.append(passenger_travel_time)


        for initial_state, decision_state in zip(self.initial_data, self.decision_states):
            if initial_state.current_time == decision_state.current_time:
                #print("----------------------result_rollout---------------------------------------------------------------")
                #print("Zeitpunkt:", decision_state.current_time)
                #print("Passenger", initial_state.passenger_counts)
                #print("reposition_actions:", decision_state.reposition_actions)
                #print("Fahrzeugposition", decision_state.vehicle_position)
                #print(f"Anzahl der Fahrzeuge an den Stationen:", decision_state.vehicle_counts)
                #print(f"Repositionsezeit:", sum(decision_state.reposition_times.values()))

                self.collected_data .append({
                    "Zeitpunkt": decision_state.current_time,
                    "Repositionsezeit": sum(decision_state.reposition_times.values())
                })

                total_travel_time = 0
                for vehicle_id, reposition_time in decision_state.reposition_times.items():
                    #print(f"Fahrzeug {vehicle_id}: Repositionierungszeit = {reposition_time} Minuten")
                    total_travel_time += reposition_time

                #print("Gesamtreisezeit für diesen Zustand:", total_travel_time)
                total_travel_time_sum += total_travel_time
                total_reposition_actions_count += len(decision_state.reposition_actions)

        # Berechnen der Durchschnittswerte außerhalb der Schleife
        average_travel_time = total_travel_time_sum / total_reposition_actions_count if total_reposition_actions_count > 0 else 0
        #print("----------------------Ergebnisse---------------------------------------------------------------")
        #print("Gesamtreisezeit aller Zustände:", total_travel_time_sum)
        #print("Gesamtzahl der Repositionsaktionen:", total_reposition_actions_count)
        #print("Durchschnittliche Reisezeit:", average_travel_time)

        #print("----------------------Ergebnisse---------------------------------------------------------------")

        #print("Durchschnittliche Wartezeit der Passagiere:", average_waiting_time)
        #print("Durchschnittliche Gesamtreisezeit:", average_travel_time)


        #print("----------------------best_actions--------------------------------------------------------------")

        #for time, action in self.best_actions_history.items():
            #print(f"Zeitpunkt: {time}, Beste Aktion: {action}")
        #print("---------------------passenger_travel_time------------------------------------------------------")
        #print("self.passenger_travel_data",self.passenger_travel_data)
        #print("passenger_travel_time", passenger_travel_time)

        #print( "----------------------Passenger wait_time--------------------------------------------------------------")
        for passenger_id, passenger in simulation_manager.passengers.items():
            arrival_time = passenger.arrival_time
            #print(f"Passenger ID: {passenger.passenger_id}, arrival_time: {arrival_time}")

            if "roll" not in passenger_id:
                #print(f"Passenger ID: {passenger.passenger_id}, Wait Time: {passenger.wait_time}")
                #total_wait_time += passenger.wait_time
                #count_passengers += 1
                self.passenger_list.append({
                    "Passenger ID": passenger.passenger_id,
                    "Total Waiting Time (Minutes)": passenger.wait_time
                })
                if 7 * 60 <= arrival_time < 9 * 60 or 17 * 60 <= arrival_time < 19 * 60:
                    self.peak_passenger_list.append({
                        "Passenger ID": passenger.passenger_id,
                        "Waiting Time (Minutes)": passenger.wait_time
                    })

        csv_paths = self.create_csv_files(self.passenger_travel_data,self.collected_data, self.passenger_list, self.peak_passenger_list)
        return csv_paths


    def create_csv_files(slef, passenger_travel_data, collected_data, passenger_list, peak_passenger_list):

        # Erstellen der DataFrames
        df_passenger_travel = pd.DataFrame(passenger_travel_data)
        df_reposition = pd.DataFrame(collected_data)
        df_passenger_wait = pd.DataFrame(passenger_list)
        df_peak_passenger_wait = pd.DataFrame(peak_passenger_list)

        # Speichern der DataFrames als CSV-Dateien
        csv_path_travel_time = "passenger_travel_results(1.1)_rollout.csv"
        csv_path_reposition = "reposition_result(1.1)_rollout.csv"
        csv_path_passenger_wait = "simulation_results(case1.1)_passenger_wait_time_rollout.csv"
        #csv_path_peak_passenger_wait = "simulation_results(case1.1)_peak_passenger_wait_time_rollout.csv"

        df_passenger_travel.to_csv(csv_path_travel_time, index=False)
        df_reposition.to_csv(csv_path_reposition, index=False)
        df_passenger_wait.to_csv(csv_path_passenger_wait, index=False)
       #df_peak_passenger_wait.to_csv(csv_path_peak_passenger_wait, index=False)


        return csv_path_travel_time, csv_path_reposition, csv_path_passenger_wait

max_steps = 120



alpha = 0.3

mdp = DRAPRT_MDP(stations, vehicles_data,  travel_time_matrix, capacity, alpha)
reposition_strategy = BasicRepositionStrategy(stations, travel_time_matrix, capacity)
rollout = RolloutSimulation(passengers,travel_time_matrix)

event_simulator = EventSimulator(5, max_time = 120)
#event_queue = event_simulator .generate_poisson_events()

# Initialisierung des SimulationManagers
simulation_manager = SimulationManager_roll(mdp,passengers,reposition_strategy,vehicles_data, travel_time_matrix )
#rollout_manager = SimulationManager_roll(mdp,passengers,reposition_strategy,vehicles_data, travel_time_matrix)

simulation_manager.max_steps = max_steps
state = mdp.get_initial_state()
matched_state = mdp.get_initial_state()
passengers = simulation_manager.passengers

# Berechnen der durchschnittlichen Wartezeit
total_wait_time = sum(passenger.wait_time for passenger in passengers.values())
average_wait_time = total_wait_time / len(passengers) if passengers else 0




# Erzeugen der CSV-Dateien

#simulation_manager.event_next_state()
#simulation_manager.event_simulation()
#simulation_manager.result_rollout()
#simulation_manager.perform_rollouts()
simulation_manager.rollout_simulation()
simulation_manager.result_rollout()
#simulation_manager.save_wait_times_to_csv(passengers,  file_path='Rollout_Simulation_results.csv')




