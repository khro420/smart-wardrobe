"""Focused current-policy regression using synthetic detection and isolated storage."""
from unittest.mock import patch
import uuid
from fastapi.testclient import TestClient
from tests.test_workflow import app, jpeg
from tests.test_garment_workflow import Detector, GeneratedVtoffStub
from app.application.garment_processing import garment_processing_orchestrator as processing


def test_configured_wearer_can_upload_and_review_synthetic_candidates():
    owner='student1-current-policy-'+uuid.uuid4().hex
    with patch.object(processing,'get_garment_adapter',return_value=Detector()), patch.object(processing,'get_standardisation_adapter',return_value=GeneratedVtoffStub()), TestClient(app,headers={'X-User-Id':owner}) as client:
        profiles=client.get('/api/v1/account/wardrobe-profiles')
        assert profiles.status_code==200, profiles.text
        wearer=profiles.json()[0]['id']
        path=f'/api/v1/account/wardrobe-profiles/{wearer}/details'
        old=client.get(path)
        assert old.status_code==200,old.text
        updated=client.put(path,json={'version':'wearer-profile-details-1.0.0','expected_revision':old.json()['revision'],'gender_identity':'female'})
        assert updated.status_code==200,updated.text
        upload=client.post('/api/v1/processing/jobs',files={'file':('photo.jpg',jpeg(),'image/jpeg')})
        assert upload.status_code==202,upload.text
        job=client.get('/api/v1/processing/jobs/'+upload.json()['id'])
        assert job.status_code==200,job.text
        assert job.json()['status']=='review_required',job.text
        assert len(job.json()['items'])==3
