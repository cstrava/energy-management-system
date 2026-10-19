package com.ds.device.service;

import com.ds.device.entity.Device;
import com.ds.device.repository.DeviceRepository;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Service
public class DeviceService {

    private final DeviceRepository deviceRepository;

    public DeviceService(DeviceRepository deviceRepository) {
        this.deviceRepository = deviceRepository;
    }

    public List<Device> getAllDevices() {
        return deviceRepository.findAll();
    }

    public Optional<Device> getDeviceById(UUID id) {
        return deviceRepository.findById(id);
    }

    public List<Device> getDevicesByUserId(UUID userId) {
        return deviceRepository.findByUserId(userId);
    }

    public Device createDevice(Device device) {
        return deviceRepository.save(device);
    }

    public Optional<Device> updateDevice(UUID id, Device updatedDevice) {
        return deviceRepository.findById(id)
                .map(device -> {
                    device.setName(updatedDevice.getName());
                    device.setDescription(updatedDevice.getDescription());
                    device.setMaximumConsumption(updatedDevice.getMaximumConsumption());
                    device.setUserId(updatedDevice.getUserId());

                    return deviceRepository.save(device);
                });
    }

    public boolean deleteDevice(UUID id) {
        if (!deviceRepository.existsById(id)) {
            return false;
        }

        deviceRepository.deleteById(id);
        return true;
    }
}