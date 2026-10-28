
package com.ds.device.service;

import com.ds.device.dto.DeviceRequestDTO;
import com.ds.device.dto.DeviceResponseDTO;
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

    private DeviceResponseDTO toResponseDTO(Device device) {
        return new DeviceResponseDTO(
                device.getId(),
                device.getName(),
                device.getDescription(),
                device.getMaximumConsumption(),
                device.getUserId()
        );
    }

    public List<DeviceResponseDTO> getAllDevices() {
        return deviceRepository.findAll()
                .stream()
                .map(this::toResponseDTO)
                .toList();
    }

    public Optional<DeviceResponseDTO> getDeviceById(UUID id) {
        return deviceRepository.findById(id)
                .map(this::toResponseDTO);
    }

    public List<DeviceResponseDTO> getDevicesByUserId(UUID userId) {
        return deviceRepository.findByUserId(userId)
                .stream()
                .map(this::toResponseDTO)
                .toList();
    }

    public DeviceResponseDTO createDevice(DeviceRequestDTO request) {

        Device device = new Device(
                request.name(),
                request.description(),
                request.maximumConsumption(),
                request.userId()
        );

        Device savedDevice = deviceRepository.save(device);

        return toResponseDTO(savedDevice);
    }

    public Optional<DeviceResponseDTO> updateDevice(
            UUID id,
            DeviceRequestDTO request) {

        return deviceRepository.findById(id)
                .map(device -> {

                    device.setName(request.name());
                    device.setDescription(request.description());
                    device.setMaximumConsumption(
                            request.maximumConsumption()
                    );
                    device.setUserId(request.userId());

                    Device savedDevice = deviceRepository.save(device);

                    return toResponseDTO(savedDevice);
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
