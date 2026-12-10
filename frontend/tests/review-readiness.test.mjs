import test from 'node:test';
import assert from 'node:assert/strict';
import {reviewReady} from '../lib/review-readiness.ts';
const confirmed={active:true,photo:false,question:'',expired:false,garmentCount:1,manual:true,annotated:true,real:true,duplicatedMask:false,inapplicable:false,mode:'quick',unexposed:false,typesReviewed:true,withOccasion:true,occasionConfirmed:true,occasion:'',requestReady:true};
test('manual and photo reviews accept optional questions',()=>{
  for(const photo of [false,true])for(const question of ['', 'Is this suitable?'])assert.equal(reviewReady({...confirmed,photo,question}),true);
});
test('empty, unconfirmed, and unsafe garments remain blocked',()=>{
  for(const change of [{garmentCount:0},{manual:false},{annotated:false},{real:false},{duplicatedMask:true},{inapplicable:true},{typesReviewed:false},{occasionConfirmed:false}])assert.equal(reviewReady({...confirmed,...change}),false);
});
test('expired photos and historical pilot prerequisites remain blocked',()=>{
  assert.equal(reviewReady({...confirmed,photo:true,expired:true}),false);
  assert.equal(reviewReady({...confirmed,active:false}),false);
  assert.equal(reviewReady({...confirmed,active:false,photo:true,question:'goal',mode:'formal'}),false);
  assert.equal(reviewReady({...confirmed,expired:true}),true);
});
