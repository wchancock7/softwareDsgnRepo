package com.example.api;

import com.example.implementation.CategoryEntity;
import com.example.implementation.CategoryRepository;
import com.example.implementation.PetEntity;
import com.example.implementation.PetRepository;
import com.example.model.Category;
import com.example.model.Pet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Optional;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class PetApiDelegateImpl implements PetApiDelegate {

    private final PetRepository petRepository;
    private final CategoryRepository categoryRepository;

    public PetApiDelegateImpl(
            PetRepository petRepository,
            CategoryRepository categoryRepository) {
        this.petRepository = petRepository;
        this.categoryRepository = categoryRepository;
    }

    @Override
    @Transactional(readOnly = true)
    public ResponseEntity<Pet> getPetById(Long petId) {
        Integer databaseId = toDatabaseId(petId);
        if (databaseId == null) {
            return ResponseEntity.badRequest().build();
        }

        return petRepository.findById(databaseId)
                .map(entity -> ResponseEntity.ok(toApiPet(entity)))
                .orElseGet(() -> ResponseEntity.notFound().build());
    }

    @Override
    @Transactional
    public ResponseEntity<Void> addPet(Pet body) {
        if (body == null || body.getName() == null || body.getName().isBlank()) {
            return ResponseEntity.badRequest().build();
        }

        Pet.StatusEnum status = body.getStatus() == null
                ? Pet.StatusEnum.AVAILABLE
                : body.getStatus();

        PetEntity entity = new PetEntity();
        entity.setName(body.getName().trim());
        entity.setStatus(status.getValue());
        entity.setCategory(toEntityCategory(body.getCategory()));
        petRepository.save(entity);

        return ResponseEntity.status(HttpStatus.CREATED).build();
    }

    @Override
    @Transactional
    public ResponseEntity<Void> deletePet(Long petId, String apiKey) {
        Integer databaseId = toDatabaseId(petId);
        if (databaseId == null) {
            return ResponseEntity.badRequest().build();
        }

        Optional<PetEntity> pet = petRepository.findById(databaseId);
        if (pet.isEmpty()) {
            return ResponseEntity.notFound().build();
        }
        petRepository.delete(pet.get());
        return ResponseEntity.ok().build();
    }

    @Override
    @Transactional
    public ResponseEntity<Void> updatePet(Pet body) {
        if (body == null || body.getId() == null
                || body.getName() == null || body.getName().isBlank()) {
            return ResponseEntity.badRequest().build();
        }

        Integer databaseId = toDatabaseId(body.getId());
        if (databaseId == null) {
            return ResponseEntity.badRequest().build();
        }

        Optional<PetEntity> existingPet = petRepository.findById(databaseId);
        if (existingPet.isEmpty()) {
            return ResponseEntity.notFound().build();
        }

        PetEntity entity = existingPet.get();
        entity.setName(body.getName().trim());
        if (body.getStatus() != null) {
            entity.setStatus(body.getStatus().getValue());
        }
        entity.setCategory(toEntityCategory(body.getCategory()));
        petRepository.save(entity);
        return ResponseEntity.ok().build();
    }

    @Override
    @Transactional
    public ResponseEntity<Void> updatePetWithForm(
            Long petId, String name, String status) {
        Integer databaseId = toDatabaseId(petId);
        if (databaseId == null) {
            return ResponseEntity.badRequest().build();
        }

        Optional<PetEntity> existingPet = petRepository.findById(databaseId);
        if (existingPet.isEmpty()) {
            return ResponseEntity.notFound().build();
        }

        PetEntity entity = existingPet.get();
        if (name != null) {
            if (name.isBlank()) {
                return ResponseEntity.badRequest().build();
            }
            entity.setName(name.trim());
        }
        if (status != null) {
            Optional<Pet.StatusEnum> parsedStatus = parseStatus(status);
            if (parsedStatus.isEmpty()) {
                return ResponseEntity.badRequest().build();
            }
            entity.setStatus(parsedStatus.get().getValue());
        }
        petRepository.save(entity);
        return ResponseEntity.ok().build();
    }

    @Override
    @Transactional(readOnly = true)
    public ResponseEntity<List<Pet>> findPetsByStatus(List<String> statuses) {
        if (statuses == null || statuses.isEmpty()) {
            return ResponseEntity.badRequest().build();
        }

        LinkedHashSet<String> validStatuses = new LinkedHashSet<>();
        for (String status : statuses) {
            Optional<Pet.StatusEnum> parsedStatus = parseStatus(status);
            if (parsedStatus.isEmpty()) {
                return ResponseEntity.badRequest().build();
            }
            validStatuses.add(parsedStatus.get().getValue());
        }

        List<Pet> pets = petRepository
                .findAllByStatusIn(List.copyOf(validStatuses))
                .stream()
                .map(PetApiDelegateImpl::toApiPet)
                .toList();
        return ResponseEntity.ok(pets);
    }

    private CategoryEntity toEntityCategory(Category category) {
        if (category == null || category.getName() == null
                || category.getName().isBlank()) {
            return null;
        }

        String name = category.getName().trim();
        return categoryRepository.findFirstByNameIgnoreCase(name)
                .orElseGet(() -> {
                    CategoryEntity entity = new CategoryEntity();
                    entity.setName(name);
                    return categoryRepository.save(entity);
                });
    }

    private static Pet toApiPet(PetEntity entity) {
        Pet pet = new Pet()
                .id(entity.getId().longValue())
                .name(entity.getName())
                .status(Pet.StatusEnum.fromValue(entity.getStatus()));
        if (entity.getCategory() != null) {
            Category category = new Category()
                    .id(entity.getCategory().getId().longValue())
                    .name(entity.getCategory().getName());
            pet.setCategory(category);
        }
        return pet;
    }

    private static Integer toDatabaseId(Long petId) {
        if (petId == null || petId < 1 || petId > Integer.MAX_VALUE) {
            return null;
        }
        return petId.intValue();
    }

    private static Optional<Pet.StatusEnum> parseStatus(String status) {
        if (status == null) {
            return Optional.empty();
        }
        try {
            return Optional.of(Pet.StatusEnum.fromValue(status));
        } catch (IllegalArgumentException error) {
            return Optional.empty();
        }
    }
}
