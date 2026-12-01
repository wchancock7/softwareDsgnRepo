package com.example.implementation;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

import com.example.api.PetApiDelegateImpl;
import com.example.model.Pet;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.HttpStatus;
import org.springframework.test.util.ReflectionTestUtils;

@ExtendWith(MockitoExtension.class)
class PetApiDelegateImplTest {

    @Mock
    private PetRepository petRepository;

    @Mock
    private CategoryRepository categoryRepository;

    private PetApiDelegateImpl delegate;

    @BeforeEach
    void setUp() {
        delegate = new PetApiDelegateImpl(petRepository, categoryRepository);
    }

    @Test
    void listsPersistedPetsFilteredByStatus() {
        PetEntity entity = pet(7, "Milo", "available");
        when(petRepository.findAllByStatusIn(List.of("available")))
                .thenReturn(List.of(entity));

        var response = delegate.findPetsByStatus(List.of("available"));

        assertEquals(HttpStatus.OK, response.getStatusCode());
        assertNotNull(response.getBody());
        assertEquals(1, response.getBody().size());
        assertEquals(7L, response.getBody().get(0).getId());
        assertEquals("Milo", response.getBody().get(0).getName());
        verify(petRepository).findAllByStatusIn(List.of("available"));
    }

    @Test
    void addsPetToRepositoryAndUsesDatabaseGeneratedId() {
        Pet request = new Pet().id(99L).name("Milo").status(Pet.StatusEnum.SOLD);

        var response = delegate.addPet(request);

        assertEquals(HttpStatus.CREATED, response.getStatusCode());
        ArgumentCaptor<PetEntity> saved = ArgumentCaptor.forClass(PetEntity.class);
        verify(petRepository).save(saved.capture());
        assertEquals("Milo", saved.getValue().getName());
        assertEquals("sold", saved.getValue().getStatus());
        assertNull(saved.getValue().getId());
    }

    @Test
    void updatesExistingPetAndReturnsNotFoundForMissingPet() {
        PetEntity entity = pet(7, "Old name", "available");
        when(petRepository.findById(7)).thenReturn(Optional.of(entity));

        var response = delegate.updatePet(
                new Pet().id(7L).name("New name").status(Pet.StatusEnum.PENDING));

        assertEquals(HttpStatus.OK, response.getStatusCode());
        verify(petRepository).save(entity);
        assertEquals("New name", entity.getName());
        assertEquals("pending", entity.getStatus());

        when(petRepository.findById(8)).thenReturn(Optional.empty());
        assertEquals(
                HttpStatus.NOT_FOUND,
                delegate.updatePet(new Pet().id(8L).name("Missing")).getStatusCode());
    }

    @Test
    void deletesExistingPetAndReturnsNotFoundForMissingPet() {
        PetEntity entity = pet(7, "Milo", "available");
        when(petRepository.findById(7)).thenReturn(Optional.of(entity));

        assertEquals(HttpStatus.OK, delegate.deletePet(7L, null).getStatusCode());
        verify(petRepository).delete(entity);

        when(petRepository.findById(8)).thenReturn(Optional.empty());
        assertEquals(
                HttpStatus.NOT_FOUND, delegate.deletePet(8L, null).getStatusCode());
    }

    @Test
    void rejectsUnknownStatusesInsteadOfReturningAFalseSuccess() {
        assertEquals(
                HttpStatus.BAD_REQUEST,
                delegate.findPetsByStatus(List.of("unknown")).getStatusCode());
        assertEquals(
                HttpStatus.BAD_REQUEST,
                delegate.findPetsByStatus(List.of()).getStatusCode());
    }

    private static PetEntity pet(int id, String name, String status) {
        PetEntity entity = new PetEntity();
        ReflectionTestUtils.setField(entity, "id", id);
        entity.setName(name);
        entity.setStatus(status);
        return entity;
    }
}
